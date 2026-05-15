"use client";

import { useCallback, useState } from "react";
import { Clock, ListTree, Loader2, Shield } from "lucide-react";
import { toast } from "sonner";
import { Header } from "@/components/header";
import { Footer } from "@/components/footer";
import { SettingsDialog } from "@/components/settings-dialog";
import { Uploader } from "@/components/uploader";
import { YoutubeInput } from "@/components/youtube-input";
import { OptionsPanel } from "@/components/options-panel";
import { ProgressStream } from "@/components/progress-stream";
import { SummaryResult } from "@/components/summary-result";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  subscribeToJob,
  summarizeFile,
  summarizeYouTube,
  type JobResult,
  type OutputLanguage,
  type ProgressEvent,
  type SummaryStyle,
} from "@/lib/api";
import { fileFingerprint, normalizeYoutubeUrl, youtubeFingerprint } from "@/lib/source-cache";
import { hasApiKey } from "@/lib/storage";

const FEATURES = [
  { icon: ListTree, label: "Dört özet stili" },
  { icon: Clock, label: "Canlı ilerleme" },
  { icon: Shield, label: "Anahtar tarayıcıda" },
] as const;

export default function HomePage() {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [tab, setTab] = useState("file");
  const [file, setFile] = useState<File | null>(null);
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [style, setStyle] = useState<SummaryStyle>("bullets");
  const [language, setLanguage] = useState<OutputLanguage>("tr");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState<ProgressEvent | null>(null);
  const [result, setResult] = useState<JobResult | null>(null);

  const [fileSourceKey, setFileSourceKey] = useState<string | null>(null);
  const [fileFingerprintValue, setFileFingerprintValue] = useState<string | null>(null);
  const [youtubeSourceKey, setYoutubeSourceKey] = useState<string | null>(null);
  const [youtubeFingerprintValue, setYoutubeFingerprintValue] = useState<string | null>(null);

  const handleFileSelect = (selected: File | null) => {
    setFile(selected);
    if (!selected) {
      setFileSourceKey(null);
      setFileFingerprintValue(null);
      return;
    }
    const fp = fileFingerprint(selected);
    if (fp !== fileFingerprintValue) setFileSourceKey(null);
    setFileFingerprintValue(fp);
  };

  const handleYoutubeChange = (url: string) => {
    setYoutubeUrl(url);
    const fp = url.trim() ? youtubeFingerprint(url) : null;
    if (fp !== youtubeFingerprintValue) setYoutubeSourceKey(null);
    setYoutubeFingerprintValue(fp);
  };

  const startJob = useCallback(
    async (createJob: () => Promise<{ job_id: string; source_key?: string | null; cache_hit?: boolean }>) => {
      if (!hasApiKey()) {
        toast.error("Önce API anahtarınızı ayarlardan girin");
        setSettingsOpen(true);
        return;
      }

      setLoading(true);
      setProgress({ step: "queued", message: "İşlem başlatılıyor…", progress: 5 });
      setResult(null);

      try {
        const created = await createJob();
        if (created.source_key) {
          if (tab === "youtube") setYoutubeSourceKey(created.source_key);
          if (tab === "file") setFileSourceKey(created.source_key);
        }
        if (created.cache_hit) {
          toast.message("Önbellek kullanılıyor", {
            description: "Aynı medya yeniden indirilmiyor.",
          });
        }

        const unsubscribe = subscribeToJob(
          created.job_id,
          (event) => setProgress(event),
          (completed) => {
            setResult(completed);
            setLoading(false);
            const sk = completed.metadata?.source_key;
            if (typeof sk === "string") {
              if (completed.metadata?.source === "youtube") {
                setYoutubeSourceKey(sk);
                setYoutubeFingerprintValue(youtubeFingerprint(youtubeUrl));
              } else if (completed.metadata?.source === "file") {
                setFileSourceKey(sk);
                if (file) setFileFingerprintValue(fileFingerprint(file));
              }
            }
            toast.success("Özet hazır");
            unsubscribe();
          },
          (error) => {
            toast.error(error);
            setLoading(false);
            unsubscribe();
          }
        );
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Bir hata oluştu");
        setLoading(false);
      }
    },
    [file, tab, youtubeUrl]
  );

  const handleSummarize = () => {
    if (tab === "file") {
      if (!file && !fileSourceKey) {
        toast.error("Lütfen bir dosya seçin");
        return;
      }
      const fp = file ? fileFingerprint(file) : null;
      const reuseKey =
        fileSourceKey && fp && fp === fileFingerprintValue ? fileSourceKey : null;
      startJob(() => summarizeFile(reuseKey ? null : file, style, language, reuseKey));
    } else {
      const normalized = normalizeYoutubeUrl(youtubeUrl.trim());
      if (!normalized) {
        toast.error("Lütfen bir YouTube URL'si girin");
        return;
      }
      startJob(() => summarizeYouTube(normalized, style, language));
    }
  };

  const canReuseFile =
    Boolean(fileSourceKey && file && fileFingerprint(file) === fileFingerprintValue);
  const canReuseYoutube =
    Boolean(
      youtubeSourceKey &&
        youtubeUrl.trim() &&
        youtubeFingerprintValue === youtubeFingerprint(youtubeUrl)
    );

  return (
    <>
      <Header onSettingsOpen={() => setSettingsOpen(true)} />
      <SettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />

      <main className="mx-auto max-w-3xl px-4 pb-6 pt-12 sm:px-6 sm:pt-16">
        <section className="mb-12 text-center">
          <h1 className="text-[2rem] font-semibold leading-[1.15] tracking-tight sm:text-[2.35rem]">
            Uzun içeriği
            <br className="hidden sm:block" />
            <span className="text-primary"> okunur özete</span> dönüştürün
          </h1>
          <p className="lead mt-4">
            Ses, video veya YouTube — tek ekranda yükleyin, stilinizi seçin, özeti alın.
          </p>

          <ul className="mt-8 flex flex-wrap items-center justify-center gap-2">
            {FEATURES.map(({ icon: Icon, label }) => (
              <li key={label} className="feature-pill">
                <Icon className="h-3.5 w-3.5 shrink-0 text-primary/80" strokeWidth={2} />
                {label}
              </li>
            ))}
          </ul>

          {(canReuseFile || canReuseYoutube) && (
            <p className="cache-badge mt-6">Kaynak hazır — yalnızca yeni stil uygulanır</p>
          )}
        </section>

        <Card className="panel-card">
          <CardHeader className="pb-4">
            <CardTitle className="text-lg tracking-tight">Kaynak</CardTitle>
            <CardDescription className="text-[0.8125rem] leading-relaxed">
              Dosya yükleyin veya YouTube bağlantısı yapıştırın
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-8">
            <Tabs value={tab} onValueChange={setTab}>
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="file" disabled={loading}>
                  Dosya
                </TabsTrigger>
                <TabsTrigger value="youtube" disabled={loading}>
                  YouTube
                </TabsTrigger>
              </TabsList>
              <TabsContent value="file" className="mt-5">
                <Uploader file={file} onFileSelect={handleFileSelect} disabled={loading} />
              </TabsContent>
              <TabsContent value="youtube" className="mt-5 space-y-3">
                <YoutubeInput url={youtubeUrl} onUrlChange={handleYoutubeChange} disabled={loading} />
                {canReuseYoutube && (
                  <p className="text-center text-xs text-muted-foreground">
                    Bu video önbellekte — yeniden indirilmez
                  </p>
                )}
              </TabsContent>
            </Tabs>

            <div className="border-t border-border/70 pt-6">
              <p className="section-label">Özet ayarları</p>
              <OptionsPanel
                style={style}
                language={language}
                onStyleChange={setStyle}
                onLanguageChange={setLanguage}
                disabled={loading}
              />
            </div>

            <div className="space-y-4">
              <ProgressStream event={progress} visible={loading} />

              <Button
                className="h-12 w-full text-[0.9375rem] font-medium"
                size="lg"
                onClick={handleSummarize}
                disabled={loading}
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    İşleniyor…
                  </>
                ) : (
                  "Özet oluştur"
                )}
              </Button>
            </div>
          </CardContent>
        </Card>

        {result?.summary && (
          <section className="mt-10">
            <SummaryResult title={result.title} summary={result.summary} />
          </section>
        )}
      </main>

      <Footer />
    </>
  );
}
