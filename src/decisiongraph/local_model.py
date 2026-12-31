"""Connection to the locally installed Transformers runtime."""

import atexit
from contextvars import ContextVar
import json
import logging
import os
from pathlib import Path
import subprocess
import threading
from time import monotonic

from pydantic import BaseModel

_RUNTIME = Path(os.environ.get("DECISIONGRAPH_LOCAL_RUNTIME", "C:/local-llm"))
_lock = threading.Lock()
_process: subprocess.Popen[str] | None = None
model_stage = ContextVar("model_stage", default="Local inference")
logger = logging.getLogger(__name__)


class LocalModelError(RuntimeError):
    pass


def _close() -> None:
    global _process
    if _process is not None:
        _process.terminate()
        _process.wait()
        _process.stdin.close()
        _process.stdout.close()
        _process = None


atexit.register(_close)


def generate(model: str, system: str, user: str, *, max_tokens: int = 700) -> str:
    global _process
    stage = model_stage.get()
    with _lock:
        start = monotonic()
        logger.info("[%s] Generating with %s (limit %d new tokens)", stage, model, max_tokens)
        if _process is None or _process.poll() is not None:
            _close()
            python = Path(os.environ.get(
                "DECISIONGRAPH_LOCAL_PYTHON",
                str(_RUNTIME / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")),
            ))
            worker = Path(__file__).with_name("local_model_worker.py")
            if not python.is_file():
                raise LocalModelError(f"Local Transformers Python executable is missing: {python}")
            logger.info("[%s] Starting the local Transformers worker", stage)
            _process = subprocess.Popen(
                [str(python), "-u", str(worker)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                encoding="utf-8",
                env={**os.environ, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"},
            )

        try:
            request = {"path": str(_RUNTIME / "models" / model), "system": system,
                       "user": user, "max_tokens": max_tokens}
            _process.stdin.write(json.dumps(request) + "\n")
            _process.stdin.flush()
            reply = json.loads(_process.stdout.readline())
        except (OSError, ValueError) as exc:
            _close()
            raise LocalModelError("The local model worker stopped responding.") from exc

        if "error" in reply:
            logger.error("[%s] %s generation failed — %s", stage, model, reply["error"])
            raise LocalModelError(f"{model}: {reply['error']}")
        response = reply["text"]
        logger.info("[%s] %s output (%.1fs)\n%s", stage, model, monotonic() - start, response)
        return response


def structured(model: str, schema: type[BaseModel], system: str, user: str, *, max_tokens: int = 700):
    instructions = (
        f"{system}\n\nReturn one JSON object matching this JSON schema. "
        f"Write concise field values and no text outside the JSON.\n"
        f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
    )
    decoder = json.JSONDecoder()
    for attempt in range(2):
        logger.info("[%s] Requesting %s from %s (attempt %d/2)", model_stage.get(), schema.__name__, model, attempt + 1)
        reply = generate(model, instructions, user, max_tokens=max_tokens)
        for index, character in enumerate(reply):
            if character != "{":
                continue
            try:
                value, _ = decoder.raw_decode(reply[index:])
                validated = schema.model_validate(value)
            except ValueError:
                continue
            logger.info("[%s] Validated %s from %s", model_stage.get(), schema.__name__, model)
            return validated
        logger.warning("[%s] %s response failed %s validation (attempt %d/2)",
                       model_stage.get(), model, schema.__name__, attempt + 1)
        instructions += "\nYour previous response did not validate. Return a complete, shorter JSON object."
    raise LocalModelError(f"{model} did not return a valid {schema.__name__} response.")
