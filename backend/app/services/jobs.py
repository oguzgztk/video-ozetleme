import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.schemas import JobStatus, ProgressEvent


@dataclass
class Job:
    job_id: str
    status: JobStatus = JobStatus.pending
    summary: str | None = None
    title: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    events: list[ProgressEvent] = field(default_factory=list)
    _subscribers: list[asyncio.Queue] = field(default_factory=list)

    def emit(self, step: str, message: str, progress: int) -> None:
        event = ProgressEvent(step=step, message=message, progress=progress)
        self.events.append(event)
        for queue in self._subscribers:
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.append(queue)
        for event in self.events:
            queue.put_nowait(event)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        if queue in self._subscribers:
            self._subscribers.remove(queue)

    def complete(self, summary: str, title: str | None = None, metadata: dict | None = None) -> None:
        self.status = JobStatus.completed
        self.summary = summary
        self.title = title
        self.metadata = metadata or {}
        self.emit("complete", "Done", 100)
        for queue in self._subscribers:
            queue.put_nowait(None)  # sentinel

    def fail(self, error: str) -> None:
        self.status = JobStatus.failed
        self.error = error
        self.emit("error", error, 0)
        for queue in self._subscribers:
            queue.put_nowait(None)


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}

    def create(self) -> Job:
        job_id = str(uuid.uuid4())
        job = Job(job_id=job_id)
        self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def delete_old(self, max_jobs: int = 50) -> None:
        if len(self._jobs) > max_jobs:
            keys = list(self._jobs.keys())[: len(self._jobs) - max_jobs]
            for k in keys:
                del self._jobs[k]


job_store = JobStore()
