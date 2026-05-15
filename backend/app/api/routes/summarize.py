from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import resolve_api_key
from app.config import get_settings
from app.schemas import JobCreateResponse, JobStatus, OutputLanguage, SummaryStyle
from app.services.files import is_allowed_extension
from app.services.gemini import GeminiService
from app.services import media_cache
from app.services.jobs import job_store

router = APIRouter(prefix="/api", tags=["summarize"])


def _run_cached_job(
    job_id: str,
    cache_key: str,
    style: SummaryStyle,
    language: OutputLanguage,
    api_key: str,
) -> None:
    job = job_store.get(job_id)
    if not job:
        return

    entry = media_cache.get(cache_key)
    if not entry:
        job.fail("Önbellek süresi doldu. Lütfen dosyayı yeniden yükleyin.")
        return

    job.status = JobStatus.running
    try:

        def on_progress(step: str, message: str, progress: int) -> None:
            job.emit(step, message, progress)

        job.emit("cache", "Kayıtlı medya kullanılıyor", 15)
        service = GeminiService(api_key)
        summary, gemini_name = service.summarize_file(
            entry.local_path,
            style=style,
            language=language,
            source_label=entry.title,
            on_progress=on_progress,
            existing_gemini_file=entry.gemini_file_name,
            retain_gemini_upload=True,
        )
        if gemini_name:
            media_cache.update_gemini_file(cache_key, gemini_name)

        job.complete(
            summary=summary,
            title=entry.title,
            metadata={
                "source": entry.source_type,
                "source_key": cache_key,
                "from_cache": True,
            },
        )
    except Exception as e:
        import traceback

        traceback.print_exc()
        job.fail(str(e))


def _run_file_job(
    job_id: str,
    cache_key: str,
    filename: str,
    style: SummaryStyle,
    language: OutputLanguage,
    api_key: str,
) -> None:
    job = job_store.get(job_id)
    if not job:
        return

    entry = media_cache.get(cache_key)
    if not entry:
        job.fail("Medya önbelleği bulunamadı.")
        return

    job.status = JobStatus.running

    try:

        def on_progress(step: str, message: str, progress: int) -> None:
            job.emit(step, message, progress)

        service = GeminiService(api_key)
        summary, gemini_name = service.summarize_file(
            entry.local_path,
            style=style,
            language=language,
            source_label=filename,
            on_progress=on_progress,
            existing_gemini_file=entry.gemini_file_name,
            retain_gemini_upload=True,
        )
        if gemini_name:
            media_cache.update_gemini_file(cache_key, gemini_name)

        job.complete(
            summary=summary,
            title=filename,
            metadata={
                "source": "file",
                "filename": filename,
                "source_key": cache_key,
            },
        )
    except Exception as e:
        import traceback

        traceback.print_exc()
        job.fail(str(e))


@router.post("/summarize", response_model=JobCreateResponse)
async def summarize_file(
    background_tasks: BackgroundTasks,
    file: UploadFile | None = File(None),
    source_key: str | None = Form(None),
    style: SummaryStyle = Form(default=SummaryStyle.bullets),
    language: OutputLanguage = Form(default=OutputLanguage.tr),
    api_key: str = Depends(resolve_api_key),
):
    # Re-summarize from cache (new style/language, no re-upload)
    if source_key:
        entry = media_cache.get(source_key)
        if not entry:
            raise HTTPException(
                status_code=404,
                detail="Önbellek bulunamadı. Lütfen dosyayı yeniden yükleyin.",
            )
        job = job_store.create()
        job.emit("received", "Önbellekten özetleniyor", 5)
        background_tasks.add_task(
            _run_cached_job,
            job.job_id,
            source_key,
            style,
            language,
            api_key,
        )
        return JobCreateResponse(job_id=job.job_id, source_key=source_key, cache_hit=True)

    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Dosya veya source_key gerekli")

    if not is_allowed_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed: mp3, m4a, wav, flac, ogg, wma, mp4, mov, webm, mkv, avi",
        )

    settings = get_settings()
    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Max {settings.max_upload_mb} MB")

    cache_key = media_cache.file_cache_key(content)
    media_cache.store_bytes(cache_key, content, file.filename, "file", file.filename)

    job = job_store.create()
    job.emit("received", "File received", 5)

    background_tasks.add_task(
        _run_file_job,
        job.job_id,
        cache_key,
        file.filename,
        style,
        language,
        api_key,
    )

    return JobCreateResponse(job_id=job.job_id, source_key=cache_key, cache_hit=False)
