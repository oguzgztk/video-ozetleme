"use client";

import { Link2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface YoutubeInputProps {
  url: string;
  onUrlChange: (url: string) => void;
  disabled?: boolean;
}

export function YoutubeInput({ url, onUrlChange, disabled }: YoutubeInputProps) {
  return (
    <div className="space-y-3 rounded-xl border border-border bg-accent/30 p-4 ring-1 ring-border/50">
      <Label htmlFor="youtube-url" className="flex items-center gap-2 text-foreground">
        <span className="flex h-7 w-7 items-center justify-center rounded-md border border-border bg-card">
          <Link2 className="h-3.5 w-3.5 text-muted-foreground" />
        </span>
        YouTube bağlantısı
      </Label>
      <Input
        id="youtube-url"
        type="url"
        placeholder="https://www.youtube.com/watch?v=..."
        value={url}
        onChange={(e) => onUrlChange(e.target.value)}
        disabled={disabled}
        className="h-11 bg-card"
      />
      <p className="text-xs leading-relaxed text-muted-foreground">
        Ses indirilip analiz edilir. Uzun videolarda birkaç dakika sürebilir.
      </p>
    </div>
  );
}
