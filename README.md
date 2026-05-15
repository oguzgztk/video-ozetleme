# Özet — Ses & Video Özetleyici

Ses dosyaları, video dosyaları ve YouTube videolarını Google Gemini ile özetleyen modern web uygulaması.

![Önizleme](docs/screenshot.png)

> Ekran görüntüsü: Uygulamayı çalıştırdıktan sonra `docs/screenshot.png` dosyasını ekleyebilirsiniz.

## Özellikler

- **Dosya yükleme** — MP3, M4A, WAV, FLAC, MP4, MOV, WEBM ve daha fazlası
- **YouTube URL** — Bağlantıyı yapıştırın, ses indirilip özetlenir
- **Özet stilleri** — Kısa, detaylı, madde bazlı, zaman damgalı bölümler
- **Dil seçimi** — Türkçe veya İngilizce çıktı
- **Canlı ilerleme** — İşlem adımları gerçek zamanlı
- **İndirme** — Özeti `.txt` veya `.md` olarak kaydedin
- **Gizlilik** — API anahtarı yalnızca tarayıcınızda saklanır

## Mimari

| Katman   | Teknoloji                          |
|----------|-------------------------------------|
| Frontend | Next.js 15, TypeScript, Tailwind v4 |
| Backend  | FastAPI, Google Gemini, yt-dlp      |

## Gereksinimler

- Python 3.10+
- Node.js 18+
- [Google Gemini API anahtarı](https://aistudio.google.com/apikey)
- YouTube için **FFmpeg** önerilir (yoksa yt-dlp ham ses indirir; bazı videolarda yine gerekebilir)

## Kurulum

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
copy .env.example .env
```

`.env` dosyasında isteğe bağlı `GEMINI_API_KEY` tanımlayabilirsiniz; aksi halde anahtar arayüzden girilir.

```bash
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Tarayıcıda [http://localhost:3000](http://localhost:3000) adresini açın.

## Kullanım

1. Sağ üstten **Ayarlar** → Gemini API anahtarınızı girin ve kaydedin
2. **Dosya yükle** veya **YouTube** sekmesini seçin
3. Özet stili ve çıktı dilini belirleyin
4. **Özetle** düğmesine tıklayın
5. Sonucu okuyun, kopyalayın veya indirin

## API

| Endpoint | Açıklama |
|----------|----------|
| `GET /health` | Sağlık kontrolü |
| `POST /api/summarize` | Dosya yükle (multipart) |
| `POST /api/youtube` | YouTube URL (form) |
| `GET /api/jobs/{id}` | İş sonucu |
| `GET /api/jobs/{id}/events` | SSE ilerleme |

Tüm isteklerde `X-Gemini-Api-Key` header'ı kullanılabilir.

## Eski sürüm (Streamlit)

Önceki tek dosyalık uygulama [`legacy/`](legacy/) klasöründedir:

```bash
cd legacy
pip install -r requirements.txt
streamlit run app.py
```

### FFmpeg (YouTube, isteğe bağlı)

YouTube özeti için FFmpeg kurmanız önerilir:

```powershell
winget install Gyan.FFmpeg
```

Kurulumdan sonra **yeni bir terminal** açın. Kontrol:

```powershell
ffmpeg -version
```

FFmpeg yoksa uygulama çoğu videoda yine de indirmeyi dener; hata alırsanız ses dosyasını **Dosya yükle** ile gönderebilirsiniz.

## Sorun giderme

### `[WinError 10013]` — port kullanılamıyor

Bu hata genelde **8000 portunun zaten dolu** olmasından kaynaklanır (önceki `uvicorn` penceresi açık kalmış olabilir).

**Çözüm 1 — Eski süreci kapatın (PowerShell):**

```powershell
netstat -ano | findstr ":8000"
# LISTENING satırındaki PID'yi not alın, örn. 5240:
taskkill /PID 5240 /F
```

Ardından tekrar:

```powershell
uvicorn app.main:app --reload --port 8000
```

**Çözüm 2 — Farklı port kullanın:**

```powershell
uvicorn app.main:app --reload --port 8001
```

`frontend/.env.local` içinde:

```
NEXT_PUBLIC_API_URL=http://localhost:8001
```

### `ffmpeg not found` (YouTube)

yt-dlp bazı formatlar için FFmpeg ister. **Çözüm:** FFmpeg kurun (`winget install Gyan.FFmpeg`), terminali yeniden açın, backend'i yeniden başlatın. Geçici çözüm: videonun sesini indirip **Dosya yükle** sekmesinden gönderin.

## Lisans

MIT — bkz. [LICENSE](LICENSE)
