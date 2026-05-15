export function Footer() {
  return (
    <footer className="mt-16 border-t border-border/50 py-10">
      <div className="mx-auto flex max-w-3xl flex-col items-center justify-between gap-3 px-4 text-center sm:flex-row sm:px-6 sm:text-left">
        <p className="text-xs text-muted-foreground">
          API anahtarınız yalnızca tarayıcınızda saklanır.
        </p>
        <p className="text-[11px] text-muted-foreground/80">
          Gemini · yerel özet aracı
        </p>
      </div>
    </footer>
  );
}
