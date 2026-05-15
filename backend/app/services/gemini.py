import time
from collections.abc import Callable
from pathlib import Path

import google.generativeai as genai

from app.config import get_settings
from app.schemas import OutputLanguage, SummaryStyle

STYLE_PROMPTS: dict[SummaryStyle, str] = {
    SummaryStyle.short: (
        "Provide a very concise summary in 3-5 sentences. Capture only the essential message."
    ),
    SummaryStyle.detailed: (
        "Provide a detailed, well-structured summary with clear headings and subheadings. "
        "Cover all major topics discussed."
    ),
    SummaryStyle.bullets: (
        "Summarize using bullet points grouped under relevant headings. "
        "Be thorough but scannable."
    ),
    SummaryStyle.chapters: (
        "Organize the content into timestamped chapters using [mm:ss] format for each section. "
        "Each chapter should have a title and a brief description of what is discussed."
    ),
}

LANGUAGE_INSTRUCTIONS: dict[OutputLanguage, str] = {
    OutputLanguage.tr: "Write the entire summary in Turkish.",
    OutputLanguage.en: "Write the entire summary in English.",
}

AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".wma", ".flac", ".ogg", ".aac", ".opus"}


def build_prompt(style: SummaryStyle, language: OutputLanguage, source_label: str) -> str:
    style_text = STYLE_PROMPTS[style]
    lang_text = LANGUAGE_INSTRUCTIONS[language]
    suffix = Path(source_label).suffix.lower()
    media_hint = (
        "Listen to this audio carefully."
        if "audio" in source_label.lower() or suffix in AUDIO_EXTENSIONS
        else "Watch and listen to this video carefully."
    )
    return (
        f"{media_hint} Analyze the spoken content from: {source_label}.\n\n"
        f"Instructions: {style_text}\n"
        f"{lang_text}\n"
        "Use markdown formatting for headings and lists where appropriate."
    )


ProgressCallback = Callable[[str, str, int], None]


class GeminiService:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("Gemini API key is required")
        self.api_key = api_key
        self.settings = get_settings()
        genai.configure(api_key=api_key)

    def _resolve_uploaded_file(
        self,
        file_path: Path,
        existing_gemini_file: str | None,
        emit: ProgressCallback,
    ):
        if existing_gemini_file:
            try:
                uploaded = genai.get_file(existing_gemini_file)
                if uploaded.state.name == "ACTIVE":
                    emit("cache", "Gemini önbelleği kullanılıyor (yeniden yükleme yok)", 35)
                    return uploaded, False
            except Exception:
                pass

        emit("upload", "Uploading to Gemini...", 20)
        uploaded = genai.upload_file(path=str(file_path))

        emit("processing", "Processing media on server...", 40)
        while uploaded.state.name == "PROCESSING":
            time.sleep(2)
            uploaded = genai.get_file(uploaded.name)
            emit("processing", "Still processing...", 50)

        if uploaded.state.name != "ACTIVE":
            raise RuntimeError(f"File processing failed: {uploaded.state.name}")

        return uploaded, True

    def summarize_file(
        self,
        file_path: Path,
        style: SummaryStyle,
        language: OutputLanguage,
        source_label: str | None = None,
        on_progress: ProgressCallback | None = None,
        existing_gemini_file: str | None = None,
        retain_gemini_upload: bool = False,
    ) -> tuple[str, str | None]:
        label = source_label or file_path.name

        def emit(step: str, message: str, progress: int) -> None:
            if on_progress:
                on_progress(step, message, progress)

        uploaded = None
        uploaded_fresh = False
        try:
            uploaded, uploaded_fresh = self._resolve_uploaded_file(
                file_path, existing_gemini_file, emit
            )

            emit("analyze", "Generating summary...", 70)
            model = genai.GenerativeModel(self.settings.gemini_model)
            prompt = build_prompt(style, language, label)
            response = model.generate_content([uploaded, prompt])

            emit("done", "Summary complete", 100)
            if not response.text:
                raise RuntimeError("Empty response from Gemini")

            gemini_name = uploaded.name if (retain_gemini_upload and uploaded) else None
            return response.text, gemini_name
        finally:
            if uploaded and not retain_gemini_upload:
                try:
                    genai.delete_file(uploaded.name)
                except Exception:
                    pass
            elif uploaded and retain_gemini_upload and uploaded_fresh:
                pass  # kept on Gemini for cache
