import hashlib
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlparse

CACHE_DIR = Path(__file__).resolve().parents[2] / ".media_cache"
CACHE_TTL_SECONDS = 24 * 60 * 60


@dataclass
class MediaCacheEntry:
    cache_key: str
    local_path: Path
    title: str
    source_type: str  # "file" | "youtube"
    gemini_file_name: str | None = None
    created_at: float = 0.0


def _cache_dir() -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR


def normalize_youtube_url(url: str) -> str:
    url = url.strip()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().replace("www.", "")
    video_id: str | None = None

    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/")[0] or None
    elif host in ("youtube.com", "m.youtube.com", "music.youtube.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif parsed.path.startswith("/shorts/"):
            parts = [p for p in parsed.path.split("/") if p]
            video_id = parts[1] if len(parts) > 1 else None
        elif parsed.path.startswith("/embed/"):
            video_id = parsed.path.split("/")[2] if len(parsed.path.split("/")) > 2 else None

    if not video_id:
        return url
    return f"https://www.youtube.com/watch?v={video_id}"


def youtube_cache_key(url: str) -> str:
    normalized = normalize_youtube_url(url)
    digest = hashlib.sha256(normalized.encode()).hexdigest()[:16]
    return f"yt:{digest}"


def file_cache_key(content: bytes) -> str:
    digest = hashlib.sha256(content).hexdigest()
    return f"file:{digest}"


def get(cache_key: str) -> MediaCacheEntry | None:
    meta_path = _cache_dir() / f"{_safe_name(cache_key)}.json"
    if not meta_path.exists():
        return None

    import json

    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        path = Path(data["local_path"])
        if not path.exists():
            meta_path.unlink(missing_ok=True)
            return None
        if time.time() - data.get("created_at", 0) > CACHE_TTL_SECONDS:
            evict(cache_key)
            return None
        return MediaCacheEntry(
            cache_key=cache_key,
            local_path=path,
            title=data["title"],
            source_type=data["source_type"],
            gemini_file_name=data.get("gemini_file_name"),
            created_at=data.get("created_at", 0),
        )
    except Exception:
        return None


def _safe_name(cache_key: str) -> str:
    return hashlib.sha256(cache_key.encode()).hexdigest()


def put(entry: MediaCacheEntry) -> None:
    import json

    entry.created_at = time.time()
    meta_path = _cache_dir() / f"{_safe_name(entry.cache_key)}.json"
    meta_path.write_text(
        json.dumps(
            {
                "cache_key": entry.cache_key,
                "local_path": str(entry.local_path),
                "title": entry.title,
                "source_type": entry.source_type,
                "gemini_file_name": entry.gemini_file_name,
                "created_at": entry.created_at,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def update_gemini_file(cache_key: str, gemini_file_name: str | None) -> None:
    entry = get(cache_key)
    if not entry:
        return
    entry.gemini_file_name = gemini_file_name
    put(entry)


def store_bytes(cache_key: str, content: bytes, filename: str, source_type: str, title: str) -> Path:
    suffix = Path(filename).suffix or ".bin"
    dest = _cache_dir() / f"{_safe_name(cache_key)}{suffix}"
    dest.write_bytes(content)
    put(
        MediaCacheEntry(
            cache_key=cache_key,
            local_path=dest,
            title=title,
            source_type=source_type,
        )
    )
    return dest


def store_file_path(
    cache_key: str, source_path: Path, title: str, source_type: str
) -> Path:
    suffix = source_path.suffix or ".bin"
    dest = _cache_dir() / f"{_safe_name(cache_key)}{suffix}"
    if source_path.resolve() != dest.resolve():
        shutil.copy2(source_path, dest)
    put(
        MediaCacheEntry(
            cache_key=cache_key,
            local_path=dest,
            title=title,
            source_type=source_type,
        )
    )
    return dest


def evict(cache_key: str) -> None:
    entry = get(cache_key)
    meta_path = _cache_dir() / f"{_safe_name(cache_key)}.json"
    if meta_path.exists():
        meta_path.unlink(missing_ok=True)
    if entry and entry.local_path.exists():
        try:
            entry.local_path.unlink()
        except Exception:
            pass


def is_cached_path(path: Path) -> bool:
    try:
        return path.resolve().is_relative_to(_cache_dir().resolve())
    except ValueError:
        return False
