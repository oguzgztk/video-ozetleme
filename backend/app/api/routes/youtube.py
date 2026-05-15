from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException

from app.api.deps import resolve_api_key
from app.schemas import JobCreateResponse, JobStatus, OutputLanguage, SummaryStyle
from app.services.files import temp_workspace
from app.services.gemini import GeminiService
from app.services import media_cache
from app.services.jobs import job_store
from app.services.youtube import download_audio, is_valid_youtube_url

router = APIRouter(prefix="/api", tags=["youtube"])


def _run_youtube_job(
    job_id: str,
    url: str,
    style: SummaryStyle,
    language: OutputLanguage,
    api_key: str,
) -> None:
    job = job_store.get(job_id)
    if not job:
        return

    job.status = JobStatus.running
    cache_key = media_cache.youtube_cache_key(url)
    entry = media_cache.get(cache_key)

    try:
        if entry and entry.local_path.exists():
            job.emit("cache", "Önbellekten kullanılıyor (yeniden indirme yok)", 20)
            audio_path = entry.local_path
            title = entry.title
            gemini_cached = entry.gemini_file_name
        else:
            job.emit("download", "Downloading from YouTube...", 10)
            with temp_workspace() as tmpdir:
                downloaded_path, title = download_audio(url, tmpdir)
                audio_path = media_cache.store_file_path(
                    cache_key, downloaded_path, title, "youtube"
                )
            job.emit("download", f"Downloaded: {title}", 25)
            entry = media_cache.get(cache_key)
            gemini_cached = entry.gemini_file_name if entry else None

        def on_progress(step: str, message: str, progress: int) -> None:
            job.emit(step, message, progress)

        service = GeminiService(api_key)
        summary, gemini_name = service.summarize_file(
            Path(audio_path),
            style=style,
            language=language,
            source_label=f"YouTube: {title}",
            on_progress=on_progress,
            existing_gemini_file=gemini_cached,
            retain_gemini_upload=True,
        )
        if gemini_name:
            media_cache.update_gemini_file(cache_key, gemini_name)

        job.complete(
            summary=summary,
            title=title,
            metadata={
                "source": "youtube",
                "url": url,
                "source_key": cache_key,
            },
        )
    except Exception as e:
        import traceback

        traceback.print_exc()
        job.fail(str(e))


@router.post("/youtube", response_model=JobCreateResponse)
async def summarize_youtube(
    background_tasks: BackgroundTasks,
    url: str = Form(...),
    style: SummaryStyle = Form(default=SummaryStyle.bullets),
    language: OutputLanguage = Form(default=OutputLanguage.tr),
    api_key: str = Depends(resolve_api_key),
):
    url_str = media_cache.normalize_youtube_url(url.strip())
    if not is_valid_youtube_url(url_str):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    cache_key = media_cache.youtube_cache_key(url_str)
    cache_hit = media_cache.get(cache_key) is not None

    job = job_store.create()
    job.emit("received", "YouTube URL received", 5)

    background_tasks.add_task(
        _run_youtube_job,
        job.job_id,
        url_str,
        style,
        language,
        api_key,
    )

    return JobCreateResponse(job_id=job.job_id, source_key=cache_key, cache_hit=cache_hit)
