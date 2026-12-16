"""In-process async pub/sub event bus and SSE wire formatter."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncGenerator, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from app.repositories.workflow_repo import WorkflowRepository, parse_cursor
from app.schemas.common import StreamEventSchema

_publisher: ContextVar[tuple[str, str] | None] = ContextVar("workflow_publisher", default=None)


def format_sse_event(event: StreamEventSchema) -> str:
    """Serialize a typed StreamEventSchema into standard text/event-stream format."""
    payload_json = event.model_dump_json()
    return f"id: {event.event_id}\nevent: {event.event_type}\ndata: {payload_json}\n\n"


class WorkflowEventBus:
    """Thread-safe / asyncio-safe pub/sub broker decoupling execution from SSE streams."""

    def __init__(self, repository: WorkflowRepository | None = None) -> None:
        self.repository = repository
        self._history: dict[str, list[StreamEventSchema]] = defaultdict(list)
        self._subscribers: dict[str, list[asyncio.Queue[StreamEventSchema | None]]] = defaultdict(
            list
        )
        self._closed_jobs: set[str] = set()

    @contextmanager
    def publisher(self, tenant_id: str, owner: str) -> Iterator[None]:
        token = _publisher.set((tenant_id, owner))
        try:
            yield
        finally:
            _publisher.reset(token)

    async def publish(self, event: StreamEventSchema, *, checkpoint_id: str | None = None) -> None:
        """Append event to replay buffer and notify all active SSE subscribers."""
        if self.repository is not None:
            context = _publisher.get()
            if context is None:
                raise RuntimeError("Durable event publication requires workflow ownership.")
            await self.repository.append(context[0], event, context[1], checkpoint_id=checkpoint_id)
            return
        self._history[event.job_id].append(event)
        for queue in list(self._subscribers.get(event.job_id, [])):
            await queue.put(event)

    async def close_job_stream(self, job_id: str) -> None:
        """Send completion sentinel to close active SSE subscriber streams for `job_id`."""
        if self.repository is not None:
            return  # The durable job state, committed with its final event, closes replay.
        self._closed_jobs.add(job_id)
        for queue in list(self._subscribers.get(job_id, [])):
            await queue.put(None)

    async def subscribe(
        self,
        job_id: str,
        *,
        replay_existing: bool = True,
        tenant_id: str | None = None,
        after_event_id: str | None = None,
    ) -> AsyncGenerator[StreamEventSchema, None]:
        """Subscribe to real-time events for `job_id`, yielding buffered history first."""
        if self.repository is not None:
            if tenant_id is None:
                raise RuntimeError("Tenant context required for durable replay.")
            cursor = after_event_id
            parse_cursor(job_id, cursor)
            delivered = 0
            deadline = asyncio.get_running_loop().time() + 60
            while delivered < 1000 and asyncio.get_running_loop().time() < deadline:
                events, status = await self.repository.page(
                    tenant_id, job_id, cursor, limit=min(100, 1000 - delivered)
                )
                for event in events:
                    cursor = event.event_id
                    delivered += 1
                    yield event
                if not events and status not in {"queued", "running"}:
                    return
                if len(events) < 100:
                    await asyncio.sleep(0.25)
            return
        queue: asyncio.Queue[StreamEventSchema | None] = asyncio.Queue()
        self._subscribers[job_id].append(queue)
        try:
            if replay_existing:
                for past_event in list(self._history.get(job_id, [])):
                    yield past_event
                    if past_event.event_type in {"stream_complete", "stream_error"}:
                        return

            if job_id in self._closed_jobs:
                return

            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
                if item.event_type in {"stream_complete", "stream_error"}:
                    break
        finally:
            subs = self._subscribers.get(job_id)
            if subs and queue in subs:
                subs.remove(queue)
