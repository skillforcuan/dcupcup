# Ringkasan riset metadata video AI (basis dCupcup, 18 Des 2026)

## Apa yang di-embed generator
Video tidak memakai EXIF seperti foto. Yang relevan: box MP4/MOV
(encoder, creation_time, GPS, handler), XMP/C2PA (uuid/JUMBF),
string encoder SEI, watermark terlihat (pixel), dan watermark tak
terlihat (sinyal pixel/audio).
- Flow/Veo/Gemini: SynthID + C2PA ditandatangani Google LLC.
- Runway: C2PA semua paket. Grok: watermark terlihat semua tier.
- Kling/Seedance: C2PA tidak ditemukan di tes API; watermark tak
  terlihat diklaim di ketentuan (belum pasti). Wan: label dari host API.
- Host/API menentukan pelabelan; perlakukan semua input sebagai AI
  untuk keperluan disclosure.

## Metode foto -> video
Re-save pixel bersih (seperti membersihkan foto dengan Pillow)
diterjemahkan menjadi: decode -> edit nyata -> re-encode penuh
(filter graph FFmpeg), tidak pernah stream-copy. Metadata pribadi
terbuang lewat container baru; sinyal pixel/audio (watermark terlihat
dan tak terlihat, petunjuk classifier) tetap ada.

## Kebijakan platform (ringkas)
- YouTube/Meta/TikTok mewajibkan disclosure konten AI realistis dan
  bisa memberi label otomatis via C2PA, watermark tak terlihat, dan
  classifier konten.
- Label saja tidak merusak reach/monetisasi menurut pernyataan
  platform; AI realistis tanpa disclosure berisiko removal,
  ineligibility rekomendasi, dan suspensi program partner.
- Risiko monetisasi YouTube yang nyata adalah konten inautentik /
  produksi massal, bukan labelnya.

## Kesimpulan desain dCupcup
Editor yang sah + kebersihan metadata pribadi + metadata file
profesional + checklist disclosure. Tidak memalsukan metadata kamera,
tidak menutupi watermark untuk menyembunyikan asal AI, tidak
mengklaim output sebagai rekaman kamera asli.
