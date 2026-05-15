"use client";

import { cn } from "@/lib/utils";
import type { ProgressEvent } from "@/lib/api";

interface ProgressStreamProps {
  event: ProgressEvent | null;
  visible: boolean;
}

export function ProgressStream({ event, visible }: ProgressStreamProps) {
  if (!visible) return null;

  const display = event ?? {
    step: "waiting",
    message: "Bağlantı kuruluyor…",
    progress: 3,
  };

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-card ring-1 ring-border/60">
      <div className="flex items-center justify-between gap-3 px-4 py-3">
        <span className="text-sm text-muted-foreground">{display.message}</span>
        <span className="font-mono text-xs tabular-nums text-foreground/80">
          {display.progress}%
        </span>
      </div>
      <div className="h-1 bg-muted">
        <div
          className={cn("h-full bg-primary transition-all duration-500 ease-out")}
          style={{ width: `${display.progress}%` }}
        />
      </div>
    </div>
  );
}
