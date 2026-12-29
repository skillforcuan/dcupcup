# dCupcup Drama Pipeline Framework (locked 2026-12-29, user-approved)

Applies to every short drama / conversation video from 2026-12-29 onward.
User verdict on the proof render: "nah ini lebih bagus ... saya suka dan
terapkan ke video-video selanjutnya."

## Workflow, in order
1. **Probe** each clip (resolution/fps/duration/audio); concat in upload order.
2. **Transcribe** the dialogue automatically (faster-whisper, Indonesian
   forced, word timestamps). Correct obvious mishearings against context.
   Never wait for the user to supply a subtitle block for conversation video.
3. **Understand the script** before writing anything: who accuses/judges
   whom of what, the twist (who actually did it and why), who is exposed
   at the end and by what irony.
4. **Hook** (first seconds, top center): Anton UPPERCASE, size tiers by
   length (<=20 chars 108px/1 line, 21-34 96px, 35-52 88px, 53-72 80px/3, >72 72px; enlarged 2026-12-29 for phone readability, widths measured against the 880px max),
   top edge y=300, side margins 100 (max width 880), balanced semantic
   wrap with no orphan word, outline 8, shadow 4, visible from frame 0,
   hold clamp(0.9+chars/18, 2.5, 4.0)s.
5. **Subtitle one word at a time**: each word appears alone and is replaced
   by the next exactly in sync with speech ("aku" -> "makan" -> "tempe").
   NOT karaoke groups, NOT phrase highlighting. Plus Jakarta Sans ExtraBold
   84px (bundled font; enlarged from 76 for phone readability), white,
   outline 7, shadow 3, margins 130,
   MarginV 520 (bottom edge y=1400), pop 92->100% in 70ms, word clears
   0.35s after ending on long pauses.
6. **Moral outro 2.2s** (drama only; shortened from 3s per 2026-12-29
   outro-audio research): grab the climax scene frame from the video
   itself, gaussian blur sigma 45 + darken + vignette, centered
   "PESAN MORAL" label (Anton 48px #FFD400) above the moral text
   (PJS ExtraBold 72px, 64px if 4 lines; enlarged for phone readability), fade in/out. AUDIO: synthesized
   pad+pluck music must be clearly audible at -19 to -18 LUFS short-term
   (measured -18.3); the old -26 LUFS bed read as silence on phone
   speakers = "video over, swipe" cue costing completion/loop. No
   platform penalty for quiet tails was found; the cost is behavioural.
   No whoosh/notification sting. No trending/library music (licensing/
   mute risk, conflicting discovery data). Voiceover was researched and
   REJECTED by the user 2026-12-29: audible music only, no VO.
7. **Moral text rule**: mirror the story's specific irony, never a generic
   virtue from the title, and never a plot summary restating what happened
   (user correction 2026-12-29: a recap sentence is not a moral). Shape it
   as a lesson the viewer can carry, worded generally enough to apply
   beyond this one story (user refinement 2026-12-29: "pakaiannya", not
   "jaketnya" — the general word, not the prop): name the wrong
   behaviour, then the irony that punishes it — e.g. "Jangan nilai orang dari pakaiannya, yang
   kamu usir bisa jadi yang kamu tunggu." (Jaket Lusuh: Vera expels the
   shabby-jacketed man from the sofa she is guarding for the big client;
   he IS the big client.) Test: if the moral could fit any other video
   unchanged, it is too generic — rewrite until it only fits this story.
   Worked example: Paket Raksasa — neighbour accuses young woman of a
   debt-bought package; twist: it is the neighbour's own package, address
   borrowed to hide it from her husband. Moral: "Sering kali yang paling
   keras menuduh, justru sedang menyembunyikan perbuatannya sendiri."
8. **Master**: 1080x1920, loudness -14 LUFS dialogue, H.264 CRF18 +
   AAC 192k faststart, professional metadata (Title/Subtitle/tags/
   5-star rating, no comment), AI-disclosure reminder in delivery report.
9. **QA before delivery**: probe output, check frames (hook, a mid-dialogue
   word, outro), confirm one-word sync against word timestamps, confirm
   moral passes the generic test.

## Exceptions
- No-speech ASMR: no subtitle, no moral outro unless user asks.
- User-supplied subtitle script (PART 1/PART 2 timings): use their wording,
  still render one word at a time from those timings/transcript alignment.
- Watermark only when the user writes one; omitted field means none.
