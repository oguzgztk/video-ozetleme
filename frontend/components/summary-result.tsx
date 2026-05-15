"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Check, Copy, Download, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "sonner";

interface SummaryResultProps {
  title?: string | null;
  summary: string;
}

export function SummaryResult({ title, summary }: SummaryResultProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(summary);
    setCopied(true);
    toast.success("Panoya kopyalandı");
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = (ext: "txt" | "md") => {
    const blob = new Blob([summary], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title || "ozet"}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card className="panel-card overflow-hidden animate-in fade-in duration-500">
      <CardHeader className="border-b border-border/60 bg-accent/20">
        <div className="flex flex-row items-start justify-between gap-4 space-y-0">
          <div className="flex min-w-0 items-start gap-3">
            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-card text-primary">
              <FileText className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <p className="section-label mb-1">Sonuç</p>
              <CardTitle className="truncate text-base font-semibold">
                {title || "Özet"}
              </CardTitle>
            </div>
          </div>
          <div className="flex shrink-0 gap-1">
            <Button variant="ghost" size="icon" onClick={handleCopy} aria-label="Kopyala">
              {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => handleDownload("md")}
              aria-label="İndir"
            >
              <Download className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="pt-6">
        <article className="prose-summary max-w-none text-[0.9375rem]">
          <ReactMarkdown>{summary}</ReactMarkdown>
        </article>
        <div className="mt-6 flex flex-wrap gap-2 border-t border-border/60 pt-4">
          <Button variant="outline" size="sm" onClick={() => handleDownload("txt")}>
            .txt indir
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleDownload("md")}>
            .md indir
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
