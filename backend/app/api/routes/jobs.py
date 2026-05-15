import asyncio
import json

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.schemas import JobResult, JobStatus
from app.services.jobs import job_store

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("/{job_id}")
async def get_job(job_id: str) -> JobResult:
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResult(
        job_id=job.job_id,
        status=job.status,
        summary=job.summary,
        title=job.title,
        error=job.error,
        metadata=job.metadata or None,
    )


@router.get("/{job_id}/events")
async def job_events(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        queue = job.subscribe()
        try:
            # Replay existing events
            for event in job.events:
                yield {"event": "progress", "data": event.model_dump_json()}
            if job.status in (JobStatus.completed, JobStatus.failed):
                yield {
                    "event": "complete" if job.status == JobStatus.completed else "error",
                    "data": json.dumps(
                        {
                            "job_id": job.job_id,
                            "status": job.status.value,
                            "summary": job.summary,
                            "title": job.title,
                            "error": job.error,
                        }
                    ),
                }
                return

            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=120.0)
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
                    continue

                if item is None:
                    yield {
                        "event": "complete" if job.status == JobStatus.completed else "error",
                        "data": json.dumps(
                            {
                                "job_id": job.job_id,
                                "status": job.status.value,
                                "summary": job.summary,
                                "title": job.title,
                                "error": job.error,
                            }
                        ),
                    }
                    break

                yield {"event": "progress", "data": item.model_dump_json()}
        finally:
            job.unsubscribe(queue)

    return EventSourceResponse(event_generator())
