"use client";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { OutputLanguage, SummaryStyle } from "@/lib/api";

interface OptionsPanelProps {
  style: SummaryStyle;
  language: OutputLanguage;
  onStyleChange: (style: SummaryStyle) => void;
  onLanguageChange: (language: OutputLanguage) => void;
  disabled?: boolean;
}

const STYLE_OPTIONS: { value: SummaryStyle; label: string; hint: string }[] = [
  { value: "short", label: "Kısa özet", hint: "3–5 cümle" },
  { value: "detailed", label: "Detaylı", hint: "Başlıklı, kapsamlı" },
  { value: "bullets", label: "Madde bazlı", hint: "Taranabilir liste" },
  { value: "chapters", label: "Bölümler", hint: "Zaman damgalı" },
];

export function OptionsPanel({
  style,
  language,
  onStyleChange,
  onLanguageChange,
  disabled,
}: OptionsPanelProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <div className="space-y-2">
        <Label className="text-foreground">Özet stili</Label>
        <Select
          value={style}
          onValueChange={(v) => onStyleChange(v as SummaryStyle)}
          disabled={disabled}
        >
          <SelectTrigger className="h-11 bg-card">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {STYLE_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                <span className="flex flex-col">
                  <span>{opt.label}</span>
                </span>
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <p className="text-[11px] text-muted-foreground">
          {STYLE_OPTIONS.find((o) => o.value === style)?.hint}
        </p>
      </div>
      <div className="space-y-2">
        <Label className="text-foreground">Çıktı dili</Label>
        <Select
          value={language}
          onValueChange={(v) => onLanguageChange(v as OutputLanguage)}
          disabled={disabled}
        >
          <SelectTrigger className="h-11 bg-card">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="tr">Türkçe</SelectItem>
            <SelectItem value="en">English</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
