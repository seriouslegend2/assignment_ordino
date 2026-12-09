"""Readable LangChain callbacks for the model/tool loop."""
import logging
import time
from typing import Any

from langchain_core.callbacks import AsyncCallbackHandler

log = logging.getLogger("agent.trace")


def short(value: Any, limit: int = 1200) -> str:
    text = str(value)
    return text if len(text) <= limit else text[:limit] + " ... [truncated]"


class AgentTrace(AsyncCallbackHandler):
    """Print events when they happen, including matching tool-call IDs."""

    def __init__(self, origins: dict[str, str]):
        self.origins = origins
        self.started: dict[str, float] = {}

    async def on_chat_model_start(self, serialized: dict, messages: list, **kwargs: Any) -> None:
        log.info("MODEL request: sending conversation and tool schemas to OpenAI")

    async def on_llm_end(self, response: Any, **kwargs: Any) -> None:
        calls = []
        for group in response.generations:
            for generation in group:
                calls.extend(getattr(getattr(generation, "message", None), "tool_calls", []))
        if calls:
            for call in calls:
                log.info("MODEL chose tool: %s | args=%s | call_id=%s",
                         call.get("name"), short(call.get("args")), call.get("id"))
        else:
            log.info("MODEL response: no tool calls requested")

    async def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        log.error("MODEL request failed: %s", error)

    async def on_tool_start(self, serialized: dict, input_str: str, *, run_id: Any, **kwargs: Any) -> None:
        name = (serialized or {}).get("name") or kwargs.get("name") or "unknown"
        self.started[str(run_id)] = time.monotonic()
        log.info("TOOL start: %s | path=%s | args=%s | run_id=%s",
                 name, self.origins.get(name, "unknown"), short(input_str), run_id)

    async def on_tool_end(self, output: Any, *, run_id: Any, **kwargs: Any) -> None:
        started = self.started.pop(str(run_id), None)
        duration = f"{time.monotonic() - started:.2f}s" if started is not None else "unknown"
        log.info("TOOL result: %s | elapsed=%s | run_id=%s | model receives this result next",
                 short(output), duration, run_id)

    async def on_tool_error(self, error: BaseException, *, run_id: Any, **kwargs: Any) -> None:
        self.started.pop(str(run_id), None)
        log.error("TOOL failed: %s | run_id=%s", error, run_id)
