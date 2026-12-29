#!/usr/bin/env python3
"""Transcribe speech in 1+ clips (in concat order) to dCupcup words JSON.

Usage (run with the dCupcup venv python):
  ~/workspace/dcupcup_env/bin/python transcribe.py clip1.mp4 clip2.mp4 \
      -o words.json [--language en] [--model base]

Output: [{"word": str, "start": float, "end": float}, ...] with timestamps
offset by each preceding clip's duration, ready for dcupcup.py --words-json.
VAD filtering is on so rain/ASMR noise does not hallucinate subtitles;
for pure ASMR clips, skip subtitles entirely (see SKILL.md).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def duration_s(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", help="clips in concat/upload order")
    ap.add_argument("-o", "--output", required=True, help="words JSON output path")
    ap.add_argument("--language", default=None,
                    help="ISO code (e.g. en, id); default auto-detect")
    ap.add_argument("--model", default="base",
                    help="faster-whisper model size (default: base)")
    args = ap.parse_args()

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # xet CDN blocked here
    from faster_whisper import WhisperModel
    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    words, offset = [], 0.0
    for raw in args.inputs:
        path = Path(raw)
        if not path.exists():
            raise SystemExit(f"input not found: {path}")
        segments, info = model.transcribe(
            str(path), language=args.language, word_timestamps=True,
            vad_filter=True, vad_parameters={"min_silence_duration_ms": 500})
        count = 0
        for seg in segments:
            for w in seg.words or []:
                text = w.word.strip()
                if text:
                    words.append({"word": text,
                                  "start": round(offset + w.start, 3),
                                  "end": round(offset + w.end, 3)})
                    count += 1
        print(f"{path.name}: lang={info.language} "
              f"({info.language_probability:.2f}), {count} words, "
              f"offset={offset:.2f}s", file=sys.stderr)
        offset += duration_s(path)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(words, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"wrote {len(words)} words -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
