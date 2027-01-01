import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from decisiongraph.agents import decision_graph
from decisiongraph.agents.llm_output_schema import SupervisorPlan
from decisiongraph.agents.nodes import supervisor_agent_node
from decisiongraph.agents.nodes.verify_node import EvidenceReview, verify_node
from decisiongraph import local_model


class DecisionWorkflowTest(unittest.TestCase):
    def test_initial_question_can_use_a_single_specialist(self):
        plan = SupervisorPlan(sub_questions=[{"agent": "financial", "text": "Compare the ARR scenarios."}])
        with patch.object(supervisor_agent_node, "structured", return_value=plan):
            state = supervisor_agent_node.supervisor_agent_node(
                {"query": "What is the spread between the German Year 2 ARR scenarios?"},
            )
        scheduled = decision_graph.route_to_agents({"query": "ARR scenarios", **state})
        self.assertEqual([task.node for task in scheduled], ["financial"])

    def test_logs_include_raw_model_output_on_both_attempts(self):
        worker = Mock()
        worker.poll.return_value = None
        first = "A response that is not JSON"
        second = '{"sub_questions":[]}'
        worker.stdout.readline.side_effect = [json.dumps({"text": text}) for text in (first, second)]

        with patch.object(local_model, "_process", worker), self.assertLogs("decisiongraph.local_model") as logs:
            plan = local_model.structured("qwen", SupervisorPlan, "Plan.", "Question.")
        self.assertEqual(plan.sub_questions, [])
        captured = "\n".join(logs.output)
        self.assertIn(first, captured)
        self.assertIn(second, captured)
        self.assertIn("attempt 2/2", captured)
        self.assertIn("Validated SupervisorPlan", captured)

    def test_review_survives_reopen_and_targets_revisions(self):
        def initial_plan(*args, **kwargs):
            if "Revision " in args[3]:
                self.assertIn("Recheck costs", args[3])
                return SupervisorPlan(sub_questions=[{"agent": "financial", "text": "Check the budget."}])
            return SupervisorPlan(sub_questions=[])

        calls = []

        def specialist(name):
            def research(state):
                calls.append(name)
                return {f"{name}_findings": {"findings": name}}
            return research

        def synthesize(state):
            self.assertTrue(all(f"{name}_findings" in state for name in decision_graph.SPECIALISTS))
            return {"final_report": f"Draft {state['revision_count']}"}

        names = decision_graph.SPECIALISTS
        config = {"configurable": {"thread_id": "review-test"}}
        with (
            TemporaryDirectory() as temp,
            patch.object(supervisor_agent_node, "structured", side_effect=initial_plan),
            patch.dict(names, {name: specialist(name) for name in names}),
            patch.object(decision_graph, "synthesizer_agent_node", synthesize),
            patch.object(decision_graph, "verify_node", lambda state: {}),
        ):
            filename = str(Path(temp) / "checkpoint.sqlite")
            with SqliteSaver.from_conn_string(filename) as saver:
                app = decision_graph.build_graph(saver)
                with self.assertLogs("decisiongraph.agents.decision_graph") as logs:
                    first = app.invoke({"query": "Should we launch SaaS in Germany?"}, config)
                self.assertEqual(first["__interrupt__"][0].value["report"], "Draft 0")
                self.assertCountEqual(calls, names)
                captured = "\n".join(logs.output)
                self.assertIn("[Supervisor] Started", captured)
                self.assertIn("[Market] Completed", captured)
                self.assertIn("[Synthesis] Completed", captured)
                self.assertIn("[Evidence Verification] Completed", captured)
                self.assertIn("[Human Review] Paused", captured)

            with SqliteSaver.from_conn_string(filename) as saver:
                app = decision_graph.build_graph(saver)
                invalid = app.invoke(Command(resume={"decision": "typo"}), config)
                self.assertIn("error", invalid["__interrupt__"][0].value)
                for count in (1, 2):
                    calls.clear()
                    revised = app.invoke(
                        Command(resume={"decision": "needs_revision", "feedback": "Recheck costs"}), config,
                    )
                    self.assertEqual(calls, ["financial"])
                    self.assertEqual(revised["revision_count"], count)
                    self.assertEqual(revised["__interrupt__"][0].value["report"], f"Draft {count}")
                self.assertEqual(revised["__interrupt__"][0].value["choices"], ["approved", "rejected"])

                final = app.invoke(Command(resume={"decision": "approved"}), config)
                self.assertTrue(final["final_report"].endswith("**approved**"))
                self.assertEqual(len(final["review_history"]), 3)
                self.assertEqual(app.get_state(config).next, ())

                rejected_config = {"configurable": {"thread_id": "rejected-test"}}
                app.invoke({"query": "Should we launch SaaS in Germany?"}, rejected_config)
                rejected = app.invoke(Command(resume={"decision": "rejected"}), rejected_config)
                self.assertTrue(rejected["final_report"].endswith("**rejected**"))
                self.assertEqual(app.get_state(rejected_config).next, ())

    def test_out_of_scope_question_skips_research(self):
        with patch.object(
            supervisor_agent_node, "structured",
            return_value=SupervisorPlan(in_scope=False, sub_questions=[]),
        ):
            app = decision_graph.build_graph()
            result = app.invoke(
                {"query": "Write a cake recipe."}, {"configurable": {"thread_id": "out-of-scope"}},
            )
        self.assertIn("Technology / SaaS", result["final_report"])
        self.assertNotIn("__interrupt__", result)

    def test_invalid_citations_cannot_verify_a_claim_or_recommendation(self):
        state = {
            "query": "Should we launch?",
            "draft": {
                "decision": "go", "rationale": "An unsupported claim", "citations": ["FAKE"],
                "claims": [{"topic": "Market", "text": "Pilot received interest.", "citations": ["D1"]}],
                "gaps": [], "conflicts": [],
            },
            "evidence": {"D1": {"source": "Pilot notes", "excerpt": "Three firms requested a trial."}},
        }
        with patch(
            "decisiongraph.agents.nodes.verify_node.structured",
            return_value=EvidenceReview(supported_ids=["C1", "decision"], critical_gaps=[], conflicts=[]),
        ):
            result = verify_node(state)
        self.assertEqual(result["verification"]["decision"], "defer")
        self.assertEqual(result["verification"]["supported_ids"], ["C1"])
        self.assertIn("[D1] Pilot notes", result["final_report"])
        self.assertNotIn("FAKE", result["final_report"])


if __name__ == "__main__":
    unittest.main()
