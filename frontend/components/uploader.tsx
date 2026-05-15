"use client";

import { useCallback, useState } from "react";
import { FileAudio, FileVideo, Upload, X } from "lucide-react";
import { cn, formatFileSize } from "@/lib/utils";
import { Button } from "@/components/ui/button";

const ACCEPTED =
  ".mp3,.m4a,.wav,.flac,.ogg,.wma,.aac,.mp4,.mov,.webm,.mkv,.avi,.m4v";

interface UploaderProps {
  file: File | null;
  onFileSelect: (file: File | null) => void;
  disabled?: boolean;
}

export function Uploader({ file, onFileSelect, disabled }: UploaderProps) {
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      if (disabled) return;
      const dropped = e.dataTransfer.files[0];
      if (dropped) onFileSelect(dropped);
    },
    [disabled, onFileSelect]
  );

  const isVideo =
    file?.type.startsWith("video/") ||
    /\.(mp4|mov|webm|mkv|avi|m4v)$/i.test(file?.name || "");

  if (file) {
    return (
      <div className="flex items-center gap-4 rounded-xl border border-border bg-accent/50 p-4 ring-1 ring-border/60">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-primary/20 bg-primary/10 text-primary">
          {isVideo ? <FileVideo className="h-5 w-5" /> : <FileAudio className="h-5 w-5" />}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium">{file.name}</p>
          <p className="text-xs text-muted-foreground">{formatFileSize(file.size)}</p>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="shrink-0"
          onClick={() => onFileSelect(null)}
          disabled={disabled}
          aria-label="Dosyayı kaldır"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>
    );
  }

  return (
    <label
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      className={cn(
        "drop-zone-grid flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-14 transition-all duration-200",
        dragOver
          ? "border-primary bg-primary/5 scale-[1.01] shadow-sm"
          : "border-border/90 bg-card/40 hover:border-primary/40 hover:bg-accent/30",
        disabled && "pointer-events-none opacity-50"
      )}
    >
      <input
        type="file"
        accept={ACCEPTED}
        className="hidden"
        disabled={disabled}
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onFileSelect(f);
        }}
      />
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full border border-border bg-card shadow-sm">
        <Upload className="h-5 w-5 text-muted-foreground" />
      </div>
      <p className="text-sm font-medium">Dosyayı sürükleyin veya seçin</p>
      <p className="mt-1.5 max-w-xs text-center text-xs leading-relaxed text-muted-foreground">
        MP3, M4A, WAV, FLAC · MP4, MOV, WEBM
      </p>
    </label>
  );
}
