"""In-process async pub/sub event bus and SSE wire formatter."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncGenerator

from app.schemas.common import StreamEventSchema


def format_sse_event(event: StreamEventSchema) -> str:
    """Serialize a typed StreamEventSchema into standard text/event-stream format."""
    payload_json = event.model_dump_json()
    return f"id: {event.event_id}\nevent: {event.event_type}\ndata: {payload_json}\n\n"


class WorkflowEventBus:
    """Thread-safe / asyncio-safe pub/sub broker decoupling execution from SSE streams."""

    def __init__(self) -> None:
        self._history: dict[str, list[StreamEventSchema]] = defaultdict(list)
        self._subscribers: dict[str, list[asyncio.Queue[StreamEventSchema | None]]] = defaultdict(
            list
        )
        self._closed_jobs: set[str] = set()

    async def publish(self, event: StreamEventSchema) -> None:
        """Append event to replay buffer and notify all active SSE subscribers."""
        self._history[event.job_id].append(event)
        for queue in list(self._subscribers.get(event.job_id, [])):
            await queue.put(event)

    async def close_job_stream(self, job_id: str) -> None:
        """Send completion sentinel to close active SSE subscriber streams for `job_id`."""
        self._closed_jobs.add(job_id)
        for queue in list(self._subscribers.get(job_id, [])):
            await queue.put(None)

    async def subscribe(
        self, job_id: str, *, replay_existing: bool = True
    ) -> AsyncGenerator[StreamEventSchema, None]:
        """Subscribe to real-time events for `job_id`, yielding buffered history first."""
        queue: asyncio.Queue[StreamEventSchema | None] = asyncio.Queue()
        self._subscribers[job_id].append(queue)
        try:
            if replay_existing:
                for past_event in list(self._history.get(job_id, [])):
                    yield past_event
                    if past_event.event_type in {
                        "stream_complete",
                        "stream_error",
                        "workflow_failed",
                    }:
                        return

            if job_id in self._closed_jobs:
                return

            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
                if item.event_type in {"stream_complete", "stream_error", "workflow_failed"}:
                    break
        finally:
            subs = self._subscribers.get(job_id)
            if subs and queue in subs:
                subs.remove(queue)
