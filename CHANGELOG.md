# dCupcup Changelog

## v3.0.0 — 29 Des 2026: drama pipeline framework (rilis publik pertama)
- Subtitle otomatis satu kata berganti sinkron suara untuk video
  percakapan/drama (transkrip faster-whisper, koreksi salah dengar).
- Hook diperbesar untuk keterbacaan HP: Anton uppercase, tier
  108/96/88/80px menurut panjang teks, tepi atas y=300.
- Outro pesan moral 2,2 detik: frame klimaks di-blur + label PESAN
  MORAL + moral dari analisa script (framework anti-moral-generik:
  siapa menuduh siapa, twist-nya, ironi yang membuka kedoknya).
- Rumus moral final: pelajaran umum dari ironi cerita (perilaku salah
  dengan kata umum + ironi yang menghukumnya), bukan ringkasan kejadian
  dan bukan menyebut properti video.
- Audio outro: musik sintesis terdengar jelas (-19..-18 LUFS),
  tanpa voiceover, tanpa musik trending/library.
- Semua teks diperbesar: subtitle 84px, moral 72/64px, label 48px.
- Font Plus Jakarta Sans ExtraBold dibundel (OFL) — tidak ada lagi
  fallback diam-diam ke font yang tidak terpasang.

## v2.1 — 21 Des 2026: metadata file profesional
- Komentar disclosure di properti file DIHAPUS. Pelajaran: pengingat
  untuk manusia tempatnya di laporan chat, bukan di file master.
- Setiap output sekarang membawa Title, Subtitle (WM/SubTitle = hook),
  Tags (WM/Category + keywords + XMP dc:Subject, otomatis dari
  judul/hook), Genre, Description, dan rating 5 bintang
  (WM/SharedUserRating=99 untuk bintang Windows Explorer + XMP
  Rating=5). Ditulis via ExifTool, dengan fallback pure-python
  (atom Xtra + XMP uuid) yang terverifikasi baca-balik + decode.
- Mode `--apply-metadata` untuk menerapkan metadata ke file lama
  tanpa re-encode. Semua output lama dibersihkan retroaktif.
- Loudness diverifikasi terukur setelah render: loudnorm single-pass
  bisa meleset dua arah di audio badai (target -17 terukur -19,1;
  target -15 terukur -14,5), jadi koreksi dan render ulang bila di
  luar rentang ASMR -18..-16 LUFS.

## v2 — 18 Des 2026: format input fleksibel ===
- Format resmi: blok `===` urutan rename / hook / subtitle /
  watermark, semua field opsional, blok kosong = skip, bentuk label
  diterima, input parsial diinferensi (satu teks = hook + rename;
  hook+@username; hook+subtitle multi-baris) dan interpretasinya
  dinyatakan di laporan hasil.
- Hook diperbaiki jadi BENAR-BENAR center. Di v1 margin kanan lebih
  besar demi safe-zone ikon sehingga hook geser kiri — ketahuan dari
  cek frame, bukan dari kode. Pelajaran: selalu verifikasi frame
  hasil render sebelum kirim.
- Hook otomatis dipecah 2 baris seimbang, ukuran font per panjang
  baris; hook satu baris panjang yang mengecil adalah kegagalan QA.
- Subtitle dari teks user (satu baris satu cue), watermark username
  bottom-center ~65% opacity, rename output dari teks user.
- Transkripsi dialog otomatis (faster-whisper, timestamp per kata,
  offset antar-klip, VAD anti-halusinasi di noise hujan).

## v1 — 18 Des 2026: pipeline dasar dari riset metadata
- Riset dulu, baru bangun: apa yang di-embed tiap generator
  (C2PA, SynthID, encoder tag), kebijakan label YouTube/Meta/TikTok,
  dan kebenaran keras bahwa hapus metadata tidak menjamin bebas label.
- Pipeline: probe -> normalisasi -> concat urutan upload -> upscale
  lanczos 1080p -> hook ASS -> subtitle ASS -> loudnorm -> H.264
  CRF18 faststart + laporan QA + checklist disclosure.
- Metadata pribadi (GPS/serial/author) dibuang lewat container baru;
  tidak pernah memalsukan metadata kamera.
- Spesifikasi tipografi/safe-zone hasil riset untuk hook & subtitle.

## Catatan operasional
- Upload web 2 video + teks sekaligus pernah gagal "Delivery not
  confirmed"; kirim video satu-satu tanpa teks terbukti lolos,
  teks menyusul terpisah.
- Sambungan antar-klip dan posisi hook selalu dicek dari frame
  (detik hook, sebelum/sesudah sambungan, akhir) sebelum delivery.
