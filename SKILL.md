---
name: dcupcup
description: Edit user-uploaded AI-generated videos (Flow/Veo, Gemini, Grok, Seedance, Kling, Wan, Runway, etc.) into a professional 1080p master — concat clips in upload order, upscale 720p to 1080p, rename from user text, large centered hook, automatic one-word-at-a-time speech-synced subtitles for dialogue video, watermark, loudness normalization, professional file metadata, QA report and AI-disclosure checklist. Short drama videos also get a 2.2s blurred-scene moral outro with audible soft music, the moral derived from analyzing the script. Flexible input spec with === separators, every field optional. Use when the user uploads video(s) to edit/prepare for YouTube, Facebook, Instagram, or TikTok.
---

# dCupcup v3.0 — AI Video Editor

Research basis: see `references/research-summary.md` in this package (AI-video metadata research, 18 Dec 2026). Version history: `CHANGELOG.md`. Install guide for a new Muse account: `README.md`.

## Hard truth (never promise otherwise)
- Cleaning container metadata does NOT guarantee no AI label. YouTube/Meta/TikTok require disclosure of realistic AI content and can auto-label via C2PA, invisible watermarks (Google SynthID survives crop/re-encode), and content classifiers.
- Label alone does not hurt reach/monetization per platform statements; undisclosed realistic AI risks removal, recommendation ineligibility (Meta, 2 Dec 2026), and YPP suspension (YouTube). Real YouTube monetization risk is inauthentic/mass-produced content.
- dCupcup therefore does legitimate editing + privacy hygiene + disclosure checklist. Never forge camera metadata, never crop/cover watermarks to hide AI origin, never claim output is camera-original.
- Professional file metadata (applies to every output): NO comment field and no AI wording inside the output file's properties. Every master carries Title (rename text), Subtitle (WM/SubTitle = hook text), Tags (WM/Category + keywords + XMP dc:Subject, auto-generated from title/hook, max 10), Genre (Rain ASMR/ASMR when applicable), Description (= subtitle), and 5-star rating (WM/SharedUserRating=99 for Windows Explorer stars + XMP Rating=5). Written via ExifTool when present, pure-python Xtra/XMP fallback otherwise (both verified by ExifTool readback + decode). Disclosure reminders live in the delivery report, never in file properties. `--apply-metadata FILE --title ... --meta-subtitle ...` re-applies without re-encoding.

## What generators embed (summary)
Video has no photo-style EXIF. Relevant: MP4/MOV boxes (udta/meta encoder, creation_time, GPS, handler), XMP/C2PA (uuid/JUMBF), SEI encoder strings, visible watermark (pixels), invisible watermark (pixel/audio signal).
- Flow/Veo/Gemini: SynthID + C2PA signed Google LLC; visible watermark varies by plan/region.
- Runway: C2PA all plans, visible on free. Grok: visible all tiers, C2PA undocumented. Kling/Seedance: no C2PA in API tests, invisible watermark claimed in terms (uncertain). Wan: label from API host. Pika/Luma: poorly documented. Claude is not a video generator — provenance follows the actual generator.
- Host/API determines labeling; treat every input as AI for disclosure.

## Photo clean-re-save method -> video
Pillow clean-pixel-buffer re-save translates to: decode -> real edit -> full re-encode (FFmpeg filter graph), never stream-copy. Personal metadata (GPS/serial/author) is dropped via fresh container; encoder tags normalize to the real encoder. Pixels/audio signals (visible + invisible watermarks, classifier cues) remain.

## Flexible user input (v2, user-defined 2026-12-18)
User uploads 1, 2, or more videos (concat in upload order) plus optional text. Every field is optional; adapt to what is actually given, never demand the full format.
Full format, blocks separated by a line of `===`, in this order:
```
<rename>            output file name, slugified (e.g. walking-home-together.mp4)
===
<hook>              on-screen hook, first 3-5s, TRUE CENTER top
===
<subtitle>          subtitle text, one cue per line
===
<watermark>         watermark text / username, whole video, bottom-center
```
Empty block = skip that field (e.g. blank rename + hook + blank subtitle + @username). Labeled form also accepted, any subset/order: `rename:` / `hook:` / `subtitle:` / `watermark:` (Indonesian labels nama file / username also work).
Inference when the user gives less (analyze, do not ask unless truly ambiguous):
- Single short text, no separator -> hook; output file renamed from that same text (slug).
- Two blocks: second is @username/single token -> hook + watermark; second is multi-line/long -> hook + subtitle; otherwise rename + hook.
- Three blocks ending in @username: rename + hook + watermark (or hook + subtitle + watermark if middle block is multi-line/long). Otherwise rename + hook + subtitle.
- Only subtitle wanted -> labeled `subtitle:` or empty rename/hook blocks. Only hook -> single text. State the interpretation in one line in the delivery report so the user can correct it.
Subtitle timing: user lines are timed proportionally across the video as fallback; for real dialogue prefer faster-whisper word timestamps (one word at a time) and use the user's wording when alignment is clear. No-speech ASMR: no subtitle unless the user explicitly gives subtitle text.

## Pipeline (scripts/dcupcup.py)
probe/analyze -> normalize per clip (scale/crop canvas, fps 30, SAR 1, 48kHz stereo, silence if no audio) -> concat filter in upload order -> lanczos upscale + light unsharp -> centered hook ASS overlay -> subtitle ASS burn-in -> watermark ASS overlay -> loudnorm single-pass (default -14 LUFS, TP -1.5; ASMR target measured -18..-16 — single-pass loudnorm undershoots on storm audio, e.g. target -17 measured -19.1 and target -15 measured -17.1 on 2026-12-18, so verify measured loudness after render and re-render with a compensated target if outside range) -> H.264 High CRF18 maxrate12M yuv420p BT.709 faststart + AAC 192k -> QA report JSON (includes parsed_spec) + disclosure checklist.

Usage:
```
# Flexible spec (rename/hook/subtitle/watermark, any subset):
python3 scripts/dcupcup.py clip1.mp4 clip2.mp4 -o ~/workspace/your_files/dcupcup/ \
  --spec-file spec.txt --hook-seconds 3 --loudness -17 --report report.json
# Or explicit flags (override spec):
python3 scripts/dcupcup.py clip1.mp4 clip2.mp4 -o out.mp4 \
  --hook "hook text" --hook-seconds 3 \
  --subtitle-text "line one
line two"        # or --words-json words.json / --subtitle-srt subs.srt
  --watermark "@username" --title "Honest title" --report report.json
```
`-o` as a folder = file name comes from rename text, else hook text, else first clip name. Canvas: auto from first clip; vertical 1080x1920, horizontal 1920x1080. 720p input is upscaled to the 1080p canvas.

## Drama pipeline framework
For every short drama/conversation video, follow
`references/drama-pipeline-framework.md` end to end: probe -> auto-transcribe
-> understand script -> hook -> one-word-at-a-time subtitle -> 2.2s blurred
moral outro with clearly audible soft music (no voiceover) -> master + QA frames. 

## Typography / safe zones (deep-research spec)
Standing rule: conversation/dialogue
uploads ALWAYS get automatic ONE-WORD-AT-A-TIME subtitles — analyze audio,
transcribe with faster-whisper word timestamps (Indonesian forced), correct
obvious mishearings, then each word appears alone and is replaced by the
next word exactly in sync with speech ("aku" -> "makan" -> "tempe"). NOT
karaoke groups, NOT highlighted phrases. Without waiting for a subtitle
block. No-speech ASMR remains subtitle-free unless user gives subtitle text.
Style SubWord: Plus Jakarta Sans ExtraBold 84px (enlarged 2026-12-29 for
phone readability), white, outline 7, shadow 3, margins 130, MarginV 520, pop scale 92->100% in 70ms per word; word clears
0.35s after ending when the next word is >0.45s away.
DRAMA OUTRO: short drama videos get a 2.2s outro —
a scene frame grabbed from the video itself (climax moment), gaussian blur
sigma 45 + darken + vignette, centered "PESAN MORAL" label (Anton 48px
#FFD400, letter-spacing 6) above a short moral message related to
the drama (PJS ExtraBold 72px, 64px if 4 lines, max 24 chars/line), fade in/out, soft
synthesized pad+pluck music underneath, clearly audible at -19..-18 LUFS
short-term (measured -18.3; -26 read as silence and costs completion).
Outro default duration 2.2s. No voiceover (user decision after research:
audible music only). CLI: --outro-moral "text" [--outro-at SECONDS]
[--outro-seconds 2.2].
MORAL ANALYSIS FRAMEWORK (applies to every drama): NEVER write a generic moral from the title/hook alone.
First transcribe and actually understand the script, then map it:
1. Who accuses/judges whom, of what exactly?
2. What is the twist/reveal — who actually did the thing, and why?
3. Who is embarrassed/exposed at the end, and by what irony?
4. The moral must mirror THAT irony specifically, not a general virtue,
   and never read as a plot summary. Shape: name the wrong behaviour,
   then the irony that punishes it ("Jangan nilai orang dari pakaiannya,
   yang kamu usir bisa jadi yang kamu tunggu.").
Example (Paket Raksasa, 2026-12-28): neighbour accuses the young woman of
buying a huge package on debt and threatens to post it in the RT group;
twist — the package is the neighbour's own, she borrowed the young
woman's address so her husband would not know. WRONG moral (generic):
"Jangan mudah menuduh sebelum tahu kebenarannya." RIGHT moral (mirrors
the irony): "Sering kali yang paling keras menuduh, justru sedang
menyembunyikan perbuatannya sendiri." Test before rendering: could this
moral fit any other video unchanged? If yes, it is too generic — rewrite
until it only fits this story. One sentence, general enough to relate to,
specific enough to prove the script was understood.
1080x1920 HOOK: Anton UPPERCASE (display only; metadata keeps original
case), size tiers by hook length: <=20 chars 108px/1 line, 21-34 96px/2,
35-52 88px/2, 53-72 80px/3, >72 72px/3 (rewrite shorter instead).
Enlarged 2026-12-29 for phone readability; widths measured vs 880px max. Top edge
y=300 (clears strictest published top safe zone; old 270 failed YouTube's
288), side margins 100px (max width 880), balanced semantic wrap, no orphan
word, white fill, outline 8px black, shadow 4px, letter-spacing +1px.
Visible from frame 0, scale 96->100% in 100ms, fade out 200ms, hold
clamp(0.9+chars/18, 2.5, 4.0)s (flat 3s is too short for long hooks).
1080x1920 SUBTITLE: Plus Jakarta Sans ExtraBold 800 (bundled static TTF in
assets/fonts with OFL; Montserrat was silently falling back — never rely on
an unbundled family), 72px constant sentence case (old 58px was below the
BBC legibility floor), side margins 130px (max width 820), bottom edge y=1400 / MarginV 520 (organic safe zone; old 670
was an ads number and lifted text into faces), outline 6px, shadow 3px,
SRT/text cues wrap to <=22 chars/line, max 2 lines. (The karaoke-group
spec from the 2026-12-29 research was superseded the same day by the
user's one-word-at-a-time rule above.)
1920x1080: Hook Anton caps 80/72px, top 72, margins 120; subtitle PJS
ExtraBold 52px, margins 220, MarginV 110; watermark 32px.
Watermark vertical: PJS ExtraBold 38px, margins 180, MarginV 400.
Organic vs ads: no platform publishes an organic safe zone; spec above is
the organic master. If boosting as an ad, bottom safe edge rises to y=1240
and subtitle max width shrinks to 660px.

## Tool stack
Required: Python 3, FFmpeg with libass + loudnorm (check `ffmpeg -version`). Optional but recommended: ExifTool (metadata audit/write; the script has a verified pure-python fallback for rating/subtitle/tags when it is absent). Optional for automatic dialogue subtitles: faster-whisper 1.2.1 (SYSTRAN, MIT) in a venv, e.g. `python3 -m venv ~/workspace/dcupcup_env && ~/workspace/dcupcup_env/bin/pip install faster-whisper==1.2.1 av==14.2.0`, with `HF_HUB_DISABLE_XET=1` if model downloads stall. Automatic subtitles: `~/workspace/dcupcup_env/bin/python scripts/transcribe.py clip1.mp4 clip2.mp4 -o words.json [--language en]` -> word timestamps offset across clips in concat order, VAD-filtered so rain/ASMR noise does not hallucinate subtitles; feed the JSON to `dcupcup.py --words-json`. Anton font is bundled in `assets/fonts/` (SIL OFL); subtitle/watermark/moral use bundled Plus Jakarta Sans ExtraBold (OFL in assets/fonts).

## Workflow with user uploads
1. Probe each clip; report resolution/fps/duration/audio + readable provenance tags.
2. Parse the user's text with the flexible-input rules above (rename / hook / subtitle / watermark, any subset); decide canvas, subtitle mode (user text / speech -> transcribe words / ASMR -> none unless user gave subtitle text), loudness target.
3. Run dcupcup.py in upload order with --spec-file; verify parsed_spec in the report matches the interpretation, output probe (1080p, duration = sum, tags clean of personal data), and visually check one frame (hook centered, subtitle/watermark placement) before delivering — re-render if the hook shrinks or sits off-center.
4. Deliver video under its renamed file name + QA summary stating the field interpretation + disclosure checklist per platform. State plainly that AI label may still appear and disclosure toggle must be set.
