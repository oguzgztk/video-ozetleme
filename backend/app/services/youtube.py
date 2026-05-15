import re
import shutil
from pathlib import Path

import yt_dlp

YOUTUBE_URL_PATTERN = re.compile(
    r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+",
    re.IGNORECASE,
)

AUDIO_EXTENSIONS = {".m4a", ".mp3", ".opus", ".webm", ".ogg", ".wav", ".aac"}


def is_valid_youtube_url(url: str) -> bool:
    return bool(YOUTUBE_URL_PATTERN.match(url.strip()))


def _ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _build_ydl_opts(output_template: str, use_ffmpeg: bool) -> dict:
    opts: dict = {
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    if use_ffmpeg:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "m4a",
                "preferredquality": "192",
            }
        ]
    else:
        # Native audio only — no FFmpeg post-processing required
        opts["format"] = "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best"

    return opts


def _find_downloaded_audio(output_dir: Path) -> Path | None:
    candidates = [
        f
        for f in output_dir.iterdir()
        if f.is_file() and f.suffix.lower() in AUDIO_EXTENSIONS
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def download_audio(url: str, output_dir: Path) -> tuple[Path, str]:
    """Download best audio from YouTube. Returns (file_path, video_title)."""
    output_template = str(output_dir / "%(title)s.%(ext)s")
    use_ffmpeg = _ffmpeg_available()
    ydl_opts = _build_ydl_opts(output_template, use_ffmpeg)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get("title", "YouTube Video")
    except Exception as e:
        err = str(e)
        if "ffmpeg" in err.lower() or "ffprobe" in err.lower():
            raise RuntimeError(
                "YouTube ses indirmesi için FFmpeg gerekli. "
                "FFmpeg kurun (winget install Gyan.FFmpeg) veya PATH'e ekleyin. "
                "Alternatif: Dosya yükle sekmesinden ses dosyası yükleyin."
            ) from e
        raise

    audio_path = _find_downloaded_audio(output_dir)
    if not audio_path:
        raise RuntimeError("YouTube'dan ses dosyası indirilemedi.")

    return audio_path, title
