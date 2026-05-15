import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

ALLOWED_AUDIO = {".mp3", ".m4a", ".wav", ".wma", ".flac", ".ogg", ".aac", ".opus"}
ALLOWED_VIDEO = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
ALLOWED_EXTENSIONS = ALLOWED_AUDIO | ALLOWED_VIDEO


def is_allowed_extension(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def is_video(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_VIDEO


@contextmanager
def temp_workspace():
    """Create a temporary directory that is removed on exit."""
    with tempfile.TemporaryDirectory(prefix="media_summary_") as tmpdir:
        yield Path(tmpdir)


def save_upload(upload_file, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as f:
        shutil.copyfileobj(upload_file.file, f)
    return dest
