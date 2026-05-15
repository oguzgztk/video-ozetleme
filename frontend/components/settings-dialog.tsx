"use client";

import { useEffect, useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { clearApiKey, getApiKey, setApiKey } from "@/lib/storage";
import { toast } from "sonner";

interface SettingsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function SettingsDialog({ open, onOpenChange }: SettingsDialogProps) {
  const [key, setKey] = useState("");

  useEffect(() => {
    if (open) setKey(getApiKey() || "");
  }, [open]);

  const handleSave = () => {
    if (!key.trim()) {
      toast.error("API anahtarı boş olamaz");
      return;
    }
    setApiKey(key);
    toast.success("API anahtarı kaydedildi");
    onOpenChange(false);
  };

  const handleClear = () => {
    clearApiKey();
    setKey("");
    toast.success("API anahtarı silindi");
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Ayarlar</DialogTitle>
          <DialogDescription>
            Google Gemini API anahtarınız tarayıcınızda saklanır, sunucuya kalıcı olarak
            yazılmaz.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label htmlFor="api-key">Gemini API Key</Label>
            <Input
              id="api-key"
              type="password"
              placeholder="AIza..."
              value={key}
              onChange={(e) => setKey(e.target.value)}
            />
            <p className="text-xs text-muted-foreground">
              <a
                href="https://aistudio.google.com/apikey"
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-foreground"
              >
                Google AI Studio
              </a>
              üzerinden ücretsiz alabilirsiniz.
            </p>
          </div>
          <div className="flex gap-2">
            <Button onClick={handleSave} className="flex-1">
              Kaydet
            </Button>
            <Button variant="outline" onClick={handleClear}>
              Temizle
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
