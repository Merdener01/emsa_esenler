# Kurulum Kılavuzu

## 1. PostgreSQL DB oluştur

```bash
psql -U postgres -c "CREATE DATABASE emsa;"
```

## 2. Backend kurulum

```bash
cd backend

# .env dosyasını oluştur
cp .env.example .env
# İçini doldur: DATABASE_URL, ANTHROPIC_API_KEY, YOUTUBE_API_KEY

# Sanal ortam oluştur ve paketleri kur
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt

# Tabloları oluştur ve seed'i çalıştır
python seed.py

# Sunucuyu başlat
uvicorn app.main:app --reload --port 8000
```

API dökümantasyonu: http://localhost:8000/docs

## 3. Frontend kurulum

```bash
cd frontend
npm install
npm run dev
```

Uygulama: http://localhost:3000

## 4. Test akışı

1. http://localhost:3000 → Takma ad ile giriş
2. Python journey yüklenir → Yol haritası görünür
3. "Seviye Testi" → "Python Temelleri" → "Değişkenler" videosuna tıkla
4. Video izle → "Teste Geç" → 3 soruyu cevapla → Gönder
5. 2/3 doğruysa: yeşile döner, sonraki node açılır
6. Yanlışsa: zaman damgalı geri bildirim + "Tekrar Dene"

## 5. Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `DATABASE_URL` | asyncpg bağlantı stringi |
| `SYNC_DATABASE_URL` | alembic için sync bağlantı |
| `ANTHROPIC_API_KEY` | Claude API — soru üretimi için |
| `YOUTUBE_API_KEY` | YouTube Data API v3 |
| `YOUTUBE_WHITELIST_CHANNELS` | Virgülle ayrılmış kanal ID'leri |
| `RETIRE_THRESHOLD` | İçerik emekli etme eşiği (default: 0.40) |
| `MIN_SAMPLE_FOR_RETIRE` | Minimum deneme sayısı (default: 20) |
