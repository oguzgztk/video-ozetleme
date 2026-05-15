import { getApiKey } from "./storage";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const POLL_INTERVAL_MS = 2000;

export type SummaryStyle = "short" | "detailed" | "bullets" | "chapters";
export type OutputLanguage = "tr" | "en";

export interface ProgressEvent {
  step: string;
  message: string;
  progress: number;
}

export interface JobResult {
  job_id: string;
  status: "pending" | "running" | "completed" | "failed";
  summary?: string | null;
  title?: string | null;
  error?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface JobCreateResult {
  job_id: string;
  source_key?: string | null;
  cache_hit?: boolean;
}

function headers(): HeadersInit {
  const key = getApiKey();
  const h: HeadersInit = {};
  if (key) h["X-Gemini-Api-Key"] = key;
  return h;
}

function networkErrorMessage(error: unknown): string {
  if (error instanceof TypeError) {
    return `Backend'e bağlanılamadı (${API_URL}). Backend çalışıyor mu? .env.local portu uvicorn ile aynı olmalı.`;
  }
  return error instanceof Error ? error.message : "Bağlantı hatası";
}

async function apiFetch(input: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init);
  } catch (error) {
    throw new Error(networkErrorMessage(error));
  }
}

function parseSsePart(part: string): { eventType: string; data: string } | null {
  const lines = part.split("\n").map((l) => l.replace(/\r$/, ""));
  let eventType = "message";
  const dataLines: string[] = [];

  for (const line of lines) {
    if (line.startsWith("event:")) {
      eventType = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trim());
    }
  }

  const data = dataLines.join("\n");
  if (!data || data === "{}") return null;
  return { eventType, data };
}

function handleSseMessage(
  eventType: string,
  data: string,
  onProgress: (event: ProgressEvent) => void,
  onComplete: (result: JobResult) => void,
  onError: (error: string) => void
): boolean {
  if (eventType === "ping") return false;

  if (eventType === "progress") {
    try {
      onProgress(JSON.parse(data) as ProgressEvent);
    } catch {
      /* ignore malformed chunk */
    }
    return false;
  }

  if (eventType === "complete" || eventType === "error") {
    try {
      const result = JSON.parse(data) as JobResult;
      if (result.status === "failed" || eventType === "error") {
        onError(result.error || "İşlem başarısız");
      } else {
        onComplete(result);
      }
    } catch {
      onError("Sunucu yanıtı okunamadı");
    }
    return true;
  }

  return false;
}

function processSseBuffer(
  buffer: string,
  onProgress: (event: ProgressEvent) => void,
  onComplete: (result: JobResult) => void,
  onError: (error: string) => void
): string {
  const normalized = buffer.replace(/\r\n/g, "\n");
  const parts = normalized.split("\n\n");
  const remainder = parts.pop() || "";

  for (const part of parts) {
    const parsed = parseSsePart(part);
    if (!parsed) continue;
    if (handleSseMessage(parsed.eventType, parsed.data, onProgress, onComplete, onError)) {
      return "";
    }
  }

  return remainder;
}

export async function summarizeFile(
  file: File | null,
  style: SummaryStyle,
  language: OutputLanguage,
  sourceKey?: string | null
): Promise<JobCreateResult> {
  const form = new FormData();
  if (sourceKey) {
    form.append("source_key", sourceKey);
  } else if (file) {
    form.append("file", file);
  } else {
    throw new Error("Dosya veya önbellek anahtarı gerekli");
  }
  form.append("style", style);
  form.append("language", language);

  const res = await apiFetch(`${API_URL}/api/summarize`, {
    method: "POST",
    headers: headers(),
    body: form,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg).join(", ")
          : "Upload failed";
    throw new Error(message);
  }
  return res.json();
}

export async function summarizeYouTube(
  url: string,
  style: SummaryStyle,
  language: OutputLanguage
): Promise<JobCreateResult> {
  const form = new FormData();
  form.append("url", url);
  form.append("style", style);
  form.append("language", language);

  const res = await apiFetch(`${API_URL}/api/youtube`, {
    method: "POST",
    headers: headers(),
    body: form,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg).join(", ")
          : "YouTube request failed";
    throw new Error(message);
  }
  return res.json();
}

export async function getJob(jobId: string): Promise<JobResult> {
  const res = await apiFetch(`${API_URL}/api/jobs/${jobId}`, { headers: headers() });
  if (!res.ok) throw new Error("İş durumu alınamadı");
  return res.json();
}

export function subscribeToJob(
  jobId: string,
  onProgress: (event: ProgressEvent) => void,
  onComplete: (result: JobResult) => void,
  onError: (error: string) => void
): () => void {
  const controller = new AbortController();
  let finished = false;

  const finish = (handler: () => void) => {
    if (finished) return;
    finished = true;
    clearInterval(pollTimer);
    handler();
  };

  const pollTimer = setInterval(async () => {
    if (finished || controller.signal.aborted) return;
    try {
      const job = await getJob(jobId);
      if (job.status === "completed" && job.summary) {
        finish(() => onComplete(job));
      } else if (job.status === "failed") {
        finish(() => onError(job.error || "İşlem başarısız"));
      }
    } catch {
      /* polling retry on next tick */
    }
  }, POLL_INTERVAL_MS);

  (async () => {
    try {
      const res = await apiFetch(`${API_URL}/api/jobs/${jobId}/events`, {
        headers: {
          ...headers(),
          Accept: "text/event-stream",
        },
        signal: controller.signal,
      });

      if (!res.ok || !res.body) {
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        buffer = processSseBuffer(buffer, onProgress, (r) => finish(() => onComplete(r)), (e) =>
          finish(() => onError(e))
        );
        if (finished) return;
      }

      if (buffer.trim()) {
        processSseBuffer(
          buffer + "\n\n",
          onProgress,
          (r) => finish(() => onComplete(r)),
          (e) => finish(() => onError(e))
        );
      }
    } catch (e) {
      if (!controller.signal.aborted && !finished) {
        /* polling will pick up completed/failed jobs */
      }
    }
  })();

  return () => {
    controller.abort();
    clearInterval(pollTimer);
  };
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await apiFetch(`${API_URL}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
