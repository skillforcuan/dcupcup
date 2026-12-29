# dCupcup v3.0 — AI Video Editor Skill untuk Muse

Skill Muse untuk mengedit video hasil generate AI (Google Flow/Veo,
Gemini, Grok, Seedance, Kling, Wan, Runway, dll) menjadi master 1080p
siap posting di TikTok, Instagram Reels, YouTube Shorts, dan Facebook.

Dibuat dan diiterasi dari pemakaian produksi nyata. Gratis dipakai,
silakan dibagikan.

## Yang dilakukan

- Gabung 1, 2, atau lebih klip sesuai urutan upload, upscale 720p → 1080p
- **Hook** teks besar di atas layar (Anton uppercase, ukuran menyesuaikan
  panjang teks, terbaca nyaman di HP)
- **Subtitle otomatis satu kata berganti** sinkron dengan suara untuk
  video percakapan/drama — transkrip otomatis, bukan karaoke
- **Outro pesan moral 2,2 detik** khusus drama: adegan klimaks di-blur,
  teks moral yang diambil dari analisa script (bukan moral generik),
  musik lembut yang terdengar jelas, tanpa voiceover
- Watermark/username opsional, normalisasi loudness −14 LUFS
- Metadata file profesional: judul, subtitle, tags, rating 5 bintang —
  tanpa komentar aneh di properti file
- Laporan QA + checklist disclosure AI tiap platform

Catatan jujur: membersihkan metadata **tidak** menjamin bebas label AI.
Platform bisa melabeli lewat watermark tak kasat mata (mis. SynthID) dan
classifier. Skill ini melakukan editing yang sah + hygiene privasi +
pengingat disclosure. Jangan pernah memalsukan metadata kamera.

## Cara pasang di akun Muse kamu — cukup 1 pesan

Kirim **satu pesan ini** ke Muse kamu (ganti `https://github.com/skillforcuan/dcupcup` dengan URL
repo ini). Tidak perlu konfirmasi apa-apa lagi, Muse kamu yang
memasang, mengetes, dan mengaktifkannya:

```
Pasang dan aktifkan skill dcupcup dari https://github.com/skillforcuan/dcupcup sekarang: clone ke
~/workspace/custom-skills/dcupcup/, baca SKILL.md dan
references/drama-pipeline-framework.md, verifikasi ffmpeg + libass,
pasang faster-whisper bila belum ada, tes render satu video contoh,
lalu laporkan hasilnya. Setelah aktif, setiap saya upload video +
teks format ===, langsung edit pakai dCupcup tanpa tanya lagi.
```

Setelah itu tinggal upload video + rename/hook, sisanya otomatis:
subtitle satu kata sinkron suara, outro pesan moral, metadata rapi.

### Opsi B — dari file zip

1. Download `dcupcup-v3.0.0.zip` dari halaman Releases repo ini.
2. Upload zip itu ke chat Muse kamu, lalu kirim pesan aktivasi yang
   sama seperti di atas (ganti baris pertama: "Aktifkan skill dcupcup
   dari zip yang saya upload.").

Syarat: Python 3 + FFmpeg dengan libass & loudnorm (umumnya sudah ada
di workspace Muse). Opsional: ExifTool (ada fallback pure-python) dan
faster-whisper untuk subtitle otomatis — Muse kamu akan memasangnya
sesuai petunjuk di `SKILL.md` bila belum ada. Script-nya lokal semua
(ffmpeg/ffprobe), tidak mengakses jaringan atau kredensial.

## Cara pakai

Upload video (boleh lebih dari satu, urutan upload = urutan gabung),
lalu kirim teks format ini — semua field opsional:

```
<rename / nama file>
===
<hook>
===
<subtitle>
===
<watermark>
```

Contoh drama (subtitle + outro moral otomatis, cukup rename + hook):

```
Paket Raksasa Dikira Hasil Ngutang, Nama Penerimanya Bikin Tetangga Panik
===
Paket segede ini, hasil ngutang atau bukan?
```

Field yang dikosongkan berarti tidak dipakai — watermark misalnya hanya
muncul kalau kamu tulis sendiri. Contoh lengkap ada di `examples/`.

## Isi paket

```
SKILL.md                                instruksi skill untuk Muse
scripts/dcupcup.py                      pipeline render (ffmpeg)
scripts/transcribe.py                   transkrip kata-per-kata (faster-whisper)
references/drama-pipeline-framework.md  framework drama: hook/subtitle/outro/moral
references/research-summary.md          ringkasan riset metadata & platform
assets/fonts/                           Anton + Plus Jakarta Sans ExtraBold (OFL)
examples/                               contoh format spec
```

## Lisensi

MIT untuk kode dan dokumentasi (lihat `LICENSE`). Font Anton dan Plus
Jakarta Sans berlisensi SIL Open Font License 1.1 (lihat
`assets/fonts/OFL-PlusJakartaSans.txt`; Anton © Vernon Adams, OFL).

---

*English: dCupcup is a Muse skill that edits AI-generated videos into
1080p masters — concat, large hook text, automatic one-word-at-a-time
speech-synced subtitles, a 2.2s blurred moral outro for short dramas
(moral derived from script analysis, audible soft music, no voiceover),
loudness normalization, professional file metadata, QA + AI-disclosure
checklist. Install by asking your Muse to clone this repo into
`~/workspace/custom-skills/dcupcup/` and read `SKILL.md`, or upload the
release zip. MIT licensed; bundled fonts under SIL OFL.*
