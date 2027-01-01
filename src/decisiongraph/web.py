"""Local HTTP workspace for the DecisionGraph research and review workflow."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
from threading import Lock
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from langgraph.config import get_stream_writer
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from pydantic import BaseModel, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from decisiongraph.agents.decision_graph import STAGE_NAMES, build_graph
from decisiongraph.config import ROOT_DIR
from decisiongraph.local_model import model_stage

logger = logging.getLogger(__name__)
STAGE_KEYS = {label: key for key, label in STAGE_NAMES.items()}


def now():
    return datetime.now(timezone.utc).isoformat()


class NewRun(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]


class Review(BaseModel):
    decision: Literal["approved", "rejected", "needs_revision"]
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, max_length=3000)] = ""


class ActivityHandler(logging.Handler):
    """Forward graph-local log records to that run's custom stream."""

    def emit(self, record):
        stage = STAGE_KEYS.get(model_stage.get())
        if stage is None or record.name == "decisiongraph.agents.decision_graph":
            return
        try:
            writer = get_stream_writer()
        except (RuntimeError, KeyError):
            return
        if record.name == "decisiongraph.local_model" and record.msg == "[%s] %s output (%.1fs)\n%s":
            _, model, seconds, output = record.args
            writer({"type": "model", "stage": stage, "model": model, "seconds": round(seconds, 1), "output": output})
        else:
            writer({"type": "activity", "stage": stage, "level": record.levelname.lower(), "message": record.getMessage()})


@dataclass
class Investigation:
    question: str
    id: str = field(default_factory=lambda: str(uuid4()))
    graph: CompiledStateGraph = field(default_factory=build_graph)
    status: str = "queued"
    error: str | None = None
    review: dict | None = None
    state: dict = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)

    @property
    def config(self):
        return {"configurable": {"thread_id": self.id}}

    def record(self, event):
        self.events.append({"id": len(self.events) + 1, "created_at": now(), **event})


class Workspace:
    def __init__(self):
        self.current = None
        self.lock = Lock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="decisiongraph-web")

    def close(self):
        with self.lock:
            self.current = None
        self.pool.shutdown(wait=True, cancel_futures=True)

    def current_id(self):
        with self.lock:
            return self.current.id if self.current else None

    def require_current(self, run_id):
        if self.current is None or self.current.id != run_id:
            raise HTTPException(404, "This investigation is no longer available.")
        return self.current

    def discard(self, run_id):
        with self.lock:
            self.require_current(run_id)
            self.current = None

    def submit(self, question):
        run = Investigation(question)
        with self.lock:
            self.current = run
            self.pool.submit(self.execute, run)
        return {"id": run.id}

    def requeue(self, run_id, review=None):
        with self.lock:
            run = self.require_current(run_id)
            allowed = "review" if review else "failed"
            if run.status != allowed:
                raise HTTPException(409, "This investigation is not ready for that action.")
            if review and (not run.review or review.decision not in run.review["choices"]):
                raise HTTPException(409, "This draft is no longer available for that decision.")
            run.status = "queued"
            run.error = None
            run.review = None
            self.pool.submit(self.execute, run, review)
        return {"id": run.id}

    def execute(self, run, review=None):
        with self.lock:
            if self.current is not run:
                return
            run.status = "running"
            run.record({"type": "run", "state": "running",
                        "message": "Applying reviewer decision" if review else "Starting graph execution"})

        try:
            snapshot = run.graph.get_state(run.config)
            if review:
                value = Command(resume=review.model_dump())
            elif not snapshot.values:
                value = {"query": run.question, "revision_count": 0}
            else:
                value = None

            if review or not snapshot.values or (snapshot.next and not snapshot.interrupts):
                with closing(run.graph.stream(value, config=run.config, stream_mode=["custom", "updates"])) as stream:
                    for mode, event in stream:
                        with self.lock:
                            if self.current is not run:
                                return
                            if mode == "custom":
                                run.record(event)
                            else:
                                for node, update in event.items():
                                    if node != "__interrupt__" and isinstance(update, dict):
                                        run.state.update(update)

            snapshot = run.graph.get_state(run.config)
            with self.lock:
                if self.current is not run:
                    return
                run.state = dict(snapshot.values)
                run.review = snapshot.interrupts[0].value if snapshot.interrupts else None
                run.status = "review" if run.review else "completed"
                run.record({"type": "run", "state": run.status, "message":
                            "Draft ready for human review" if run.review else "Investigation complete"})
        except Exception:
            logger.exception("Workspace execution failed for %s", run.id)
            with self.lock:
                if self.current is run:
                    run.status = "failed"
                    run.error = "A workflow step failed. See the activity log and retry this investigation."
                    run.record({"type": "run", "state": "failed", "message": "Graph execution failed"})

    def detail(self, run_id, after):
        with self.lock:
            run = self.require_current(run_id)
            return {
                "id": run.id, "question": run.question, "status": run.status, "error": run.error,
                "state": dict(run.state), "events": run.events[after:], "review": run.review,
            }


def create_app():
    @asynccontextmanager
    async def lifespan(app):
        workspace = Workspace()
        app.state.workspace = workspace
        app_logger = logging.getLogger("decisiongraph")
        handler = ActivityHandler()
        prior_level = app_logger.level
        app_logger.setLevel(logging.INFO)
        app_logger.addHandler(handler)
        try:
            yield
        finally:
            workspace.close()
            app_logger.removeHandler(handler)
            app_logger.setLevel(prior_level)

    app = FastAPI(title="DecisionGraph Workspace", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def no_cache_for_research(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/current")
    def current_run():
        return {"id": app.state.workspace.current_id()}

    @app.post("/api/runs", status_code=202)
    def create_run(body: NewRun):
        return app.state.workspace.submit(body.question)

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: UUID, after: Annotated[int, Query(ge=0)] = 0):
        return app.state.workspace.detail(str(run_id), after)

    @app.delete("/api/runs/{run_id}")
    def discard_run(run_id: UUID):
        app.state.workspace.discard(str(run_id))
        return {"discarded": True}

    @app.post("/api/runs/{run_id}/review", status_code=202)
    def review_run(run_id: UUID, body: Review):
        if body.decision == "needs_revision" and not body.feedback:
            raise HTTPException(422, "Add feedback before requesting a revision.")
        return app.state.workspace.requeue(str(run_id), body)

    @app.post("/api/runs/{run_id}/retry", status_code=202)
    def retry_run(run_id: UUID):
        return app.state.workspace.requeue(str(run_id))

    dist = ROOT_DIR / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="workspace")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
