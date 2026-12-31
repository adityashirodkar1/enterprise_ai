import argparse
import logging
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from decisiongraph.agents.decision_graph import build_graph
from decisiongraph.config import PROCESSED_DIR

logger = logging.getLogger("decisiongraph.cli")


def run_investigation(parser, thread_id, question, resume):
    config = {"configurable": {"thread_id": thread_id}}
    with SqliteSaver.from_conn_string(str(PROCESSED_DIR / "decision_checkpoints.sqlite3")) as saver:
        app = build_graph(saver)
        if resume:
            logger.info("Opening saved investigation %s", thread_id)
            snapshot = app.get_state(config)
            if not snapshot.values:
                parser.error(f"No investigation found for {thread_id}.")
            if snapshot.next and not snapshot.interrupts:
                logger.info("Resuming pending step(s) %s", ", ".join(snapshot.next))
                app.invoke(None, config=config)
        else:
            logger.info("Starting investigation %s — %s", thread_id, question)
            app.invoke({"query": question, "revision_count": 0}, config=config)

        while True:
            snapshot = app.get_state(config)
            if not snapshot.interrupts:
                logger.info("Investigation %s complete", thread_id)
                print(snapshot.values.get("final_report", "No report is available."))
                return
            review = snapshot.interrupts[0].value
            logger.info("Awaiting human review for investigation %s (revision %d)", thread_id, review["revision_count"])
            print(review["report"])
            if review.get("error"):
                print(review["error"])
            try:
                options = "/".join(review["choices"])
                decision = input(f"\nReview [{options}/later]: ").strip().lower()
                if decision == "later":
                    logger.info("Review deferred. Investigation %s saved", thread_id)
                    print(f"Resume this investigation with --resume {thread_id}")
                    return
                if decision not in review["choices"]:
                    print("Choose one of the listed decisions.")
                    continue
                feedback = input("What should the next draft address? ").strip() if decision == "needs_revision" else ""
                if decision == "needs_revision" and not feedback:
                    print("Enter feedback for the revision.")
                    continue
            except (EOFError, KeyboardInterrupt):
                logger.info("Review interrupted. Investigation %s saved", thread_id)
                print(f"\nResume this investigation with --resume {thread_id}")
                return
            logger.info("Reviewer submitted %s", decision)
            app.invoke(Command(resume={"decision": decision, "feedback": feedback}), config=config)


def main():
    parser = argparse.ArgumentParser(description="Run or review a NexusWorks decision investigation.")
    parser.add_argument("question", nargs="?", help="Provide a question without the interactive prompt")
    parser.add_argument("--resume", metavar="THREAD_ID", help="Open a saved investigation")
    args = parser.parse_args()
    if args.question is not None and args.resume:
        parser.error("Provide a new question or a saved thread ID.")

    question = args.question.strip() if args.question is not None else ""
    if args.question is not None and not question:
        parser.error("A business question is required.")
    if not args.resume:
        try:
            while not question:
                question = input("What business question should DecisionGraph investigate? ").strip()
                if not question:
                    print("Enter a Technology or SaaS business question.")
        except (EOFError, KeyboardInterrupt):
            print("\nInvestigation cancelled.")
            return

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    log_path = PROCESSED_DIR / "decisiongraph.log"
    app_logger = logging.getLogger("decisiongraph")
    previous_level, previous_propagate = app_logger.level, app_logger.propagate
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False
    handlers = [logging.StreamHandler(), logging.FileHandler(log_path, encoding="utf-8")]
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    for handler in handlers:
        handler.setFormatter(formatter)
        app_logger.addHandler(handler)
    try:
        logger.info("Writing workflow and model output logs to %s", log_path)
        run_investigation(parser, args.resume or str(uuid4()), question, args.resume)
    finally:
        for handler in handlers:
            app_logger.removeHandler(handler)
            handler.close()
        app_logger.setLevel(previous_level)
        app_logger.propagate = previous_propagate


if __name__ == "__main__":
    main()
