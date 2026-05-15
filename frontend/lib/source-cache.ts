export function fileFingerprint(file: File): string {
  return `fp:${file.name}:${file.size}:${file.lastModified}`;
}

export function normalizeYoutubeUrl(url: string): string {
  const trimmed = url.trim();
  try {
    const parsed = new URL(trimmed);
    const host = parsed.hostname.replace(/^www\./, "");
    if (host === "youtu.be") {
      const id = parsed.pathname.slice(1).split("/")[0];
      return id ? `https://www.youtube.com/watch?v=${id}` : trimmed;
    }
    if (host.includes("youtube.com")) {
      if (parsed.pathname === "/watch") {
        const v = parsed.searchParams.get("v");
        return v ? `https://www.youtube.com/watch?v=${v}` : trimmed;
      }
      if (parsed.pathname.startsWith("/shorts/")) {
        const id = parsed.pathname.split("/")[2];
        return id ? `https://www.youtube.com/watch?v=${id}` : trimmed;
      }
    }
  } catch {
    return trimmed;
  }
  return trimmed;
}

export function youtubeFingerprint(url: string): string {
  return `yt:${normalizeYoutubeUrl(url)}`;
}
