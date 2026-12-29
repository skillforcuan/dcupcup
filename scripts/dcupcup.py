#!/usr/bin/env python3
"""dCupcup v2.1 — legitimate AI-video editor for Muse.

Pipeline: probe -> normalize each clip -> concat in upload order (1, 2, or
more clips) -> upscale to 1080p canvas -> centered hook text (top, 3-5s)
-> burned subtitles -> watermark/username -> loudnorm -> H.264/AAC
faststart master.

Flexible user spec (--spec / --spec-file), every field optional:
    <rename>            output file name (slugified)
    ===
    <hook>              on-screen hook, first 3-5 seconds, true center
    ===
    <subtitle>          subtitle text, one cue per line
    ===
    <watermark>         watermark text / username, whole video
Empty block = skip that field. Labeled form also works, any subset/order:
    rename: ... / hook: ... / subtitle: ... / watermark: ...
A single unlabeled text = hook (rename slug derived from it).
Explicit flags (--hook, --subtitle-text, --watermark, -o) override spec.

Metadata policy (by design):
- Personal/private metadata (GPS, device make/model/serial, author,
  project IDs) is NOT carried into the output: the file is fully
  re-encoded into a fresh container with `-map_metadata -1`.
- Encoder/container tags are normalized to the real encoder; nothing
  is forged (no fake camera make/model/GPS/time).
- Professional output metadata (user rule, 2026-12-21): NO comment
  field and no AI wording inside the output file. Instead the file
  carries Title, Subtitle (WM/SubTitle), Tags (WM/Category +
  keywords + XMP dc:Subject), Genre, Description, and a 5-star
  rating (WM/SharedUserRating=99 + XMP Rating=5), like a world-class
  editor's master file. Disclosure duty is handled in the delivery
  report/checklist, not burned into file properties. Removing
  container metadata does NOT remove invisible watermarks (e.g.
  SynthID) or platform classifiers, and does NOT remove the duty to
  disclose realistic AI content on YouTube/Meta/TikTok.
"""
import argparse, json, re, shutil, struct, subprocess, sys, unicodedata
from pathlib import Path

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def probe(path):
    r = run(["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)])
    if r.returncode != 0:
        raise SystemExit(f"ffprobe failed for {path}: {r.stderr.strip()}")
    return json.loads(r.stdout)

def summarize(path):
    p = probe(path)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    fmt = p.get("format", {})
    return {
        "file": str(path),
        "duration_s": round(float(fmt.get("duration", 0)), 3),
        "video": {k: v.get(k) for k in ("codec_name", "width", "height",
                  "avg_frame_rate", "pix_fmt", "color_space")},
        "audio": ({k: a.get(k) for k in ("codec_name", "sample_rate", "channels")}
                  if a else None),
        "format_tags": fmt.get("tags", {}),
        "stream_tags": [s.get("tags", {}) for s in p["streams"]],
    }

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def slugify(text):
    text = re.sub(r"\.(mp4|mov|mkv|webm)$", "", text.strip(), flags=re.I)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return (slug[:80].strip("-") or "dcupcup-output") + ".mp4"

LABELS = {
    "rename": "rename", "nama file": "rename", "file": "rename",
    "filename": "rename", "judul file": "rename", "output": "rename",
    "hook": "hook", "teks hook": "hook",
    "subtitle": "subtitle", "subtitles": "subtitle", "sub": "subtitle",
    "watermark": "watermark", "username": "watermark", "wm": "watermark",
}
LABEL_RE = re.compile(
    r"^\s*(" + "|".join(sorted(LABELS, key=len, reverse=True)) + r")\s*[:=]\s*(.*)$",
    re.I)

def _is_username(block):
    b = block.strip()
    return bool(b) and "\n" not in b and " " not in b and len(b) <= 40

def _is_long(block):
    return "\n" in block.strip() or len(block.split()) > 12

def parse_spec(text):
    """Flexible spec -> {rename, hook, subtitle, watermark} (any subset)."""
    text = (text or "").strip("\n")
    if not text.strip():
        return {}
    if any(LABEL_RE.match(l) for l in text.splitlines()):
        fields, current = {}, None
        for line in text.splitlines():
            if re.match(r"^\s*={3,}\s*$", line):
                current = None
                continue
            m = LABEL_RE.match(line)
            if m:
                current = LABELS[m.group(1).lower()]
                fields[current] = m.group(2)
            elif current:
                fields[current] = (fields[current] + "\n" + line).strip("\n")
        return {k: v.strip() for k, v in fields.items() if v.strip()}
    blocks = [b.strip() for b in re.split(r"(?m)^\s*={3,}\s*$", text)]
    if len(blocks) == 1:
        return {"hook": blocks[0]} if blocks[0] else {}
    if len(blocks) >= 4:
        keys = ["rename", "hook", "subtitle", "watermark"]
        merged = blocks[:2] + ["\n".join(b for b in blocks[2:-1] if b), blocks[-1]]
        return {k: v for k, v in zip(keys, merged) if v}
    if len(blocks) == 3:
        if _is_username(blocks[2]) and _is_long(blocks[1]):
            keys = ["hook", "subtitle", "watermark"]
        elif _is_username(blocks[2]):
            keys = ["rename", "hook", "watermark"]
        else:
            keys = ["rename", "hook", "subtitle"]
        return {k: v for k, v in zip(keys, blocks) if v}
    if _is_username(blocks[1]):
        keys = ["hook", "watermark"]
    elif _is_long(blocks[1]):
        keys = ["hook", "subtitle"]
    else:
        keys = ["rename", "hook"]
    return {k: v for k, v in zip(keys, blocks) if v}

def parse_srt(path):
    cues = []
    blocks = re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip())
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        for i, l in enumerate(lines):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", l)
            if m:
                g = [int(x) for x in m.groups()]
                start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
                end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
                text = " ".join(lines[i+1:]).strip()
                if text:
                    cues.append((start, end, text))
                break
    return cues

_NO_END = {"yang","di","ke","dari","untuk","dengan","tidak","sudah","akan",
           "dan","atau","tapi","karena","kalau","juga","ada","biar","supaya","agar","yang"}
_BREAK_BEFORE = {"dan","tapi","karena","kalau","lalu","terus","jadi","makanya"}

def _plain(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())

def group_words(words):
    """Karaoke groups: 3-4 words target, max 5, <=36 chars, never cross a
    sentence end or a >0.6s pause (speaker-change proxy), never end a cue
    on an Indonesian function word, prefer breaking before conjunctions."""
    groups, cur = [], []
    def flush():
        if cur: groups.append(list(cur)); cur.clear()
    for i, w in enumerate(words):
        txt = w["word"].strip()
        if cur:
            prev = cur[-1]
            gap = float(w["start"]) - float(prev["end"])
            chars = sum(len(x["word"].strip()) + 1 for x in cur) + len(txt)
            sentence_end = prev["word"].strip().endswith((".", "?", "!"))
            if sentence_end or gap > 0.6:
                flush()
            elif len(cur) >= 5 or chars > 36:
                flush()
            elif len(cur) >= 3 and _plain(txt) in _BREAK_BEFORE and _plain(prev["word"]) not in _NO_END:
                flush()
            elif len(cur) >= 4 and _plain(prev["word"]) not in _NO_END:
                flush()
        cur.append(w)
    flush()
    # merge a trailing orphan (1 word) into previous group when it fits
    if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) < 5:
        groups[-2] += groups.pop()
    return groups

def cues_from_words(path, max_words=5):
    """One word at a time, replacing in sync with speech (user rule
    2026-12-29): "aku" -> "makan" -> "tempe". Each word appears at its
    spoken onset and is replaced by the next word; on a long pause the
    word clears 0.35s after it ends instead of hanging on screen."""
    words = json.loads(Path(path).read_text(encoding="utf-8"))
    cues = []
    for i, w in enumerate(words):
        start = float(w["start"]); wend = float(w["end"])
        if i + 1 < len(words):
            nxt = float(words[i+1]["start"])
            end = nxt if nxt - wend <= 0.45 else wend + 0.35
        else:
            end = wend + 0.35
        text = r"{\fscx92\fscy92\t(0,70,\fscx100\fscy100)}" + w["word"].strip()
        cues.append((start, max(end, start + 0.12), text, "SubWord"))
    return cues

def wrap_subtitle(text, max_chars=22):
    """Wrap a subtitle cue to max 2 balanced lines of <=22 visible chars.
    ASS override tags do not count toward length."""
    if r"\N" in text:
        return text
    plain = re.sub(r"\{[^}]*\}", "", text)
    if len(plain) <= max_chars:
        return text
    tokens = text.split(" ")
    best, best_score = None, None
    for i in range(1, len(tokens)):
        l1 = len(re.sub(r"\{[^}]*\}", "", " ".join(tokens[:i])))
        l2 = len(re.sub(r"\{[^}]*\}", "", " ".join(tokens[i:])))
        score = abs(l1 - l2) + (50 if max(l1, l2) > max_chars else 0)
        if best_score is None or score < best_score:
            best, best_score = i, score
    return " ".join(tokens[:best]) + r"\N" + " ".join(tokens[best:])

def cues_from_text(text, total_dur):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) == 1 and len(lines[0].split()) > 7:
        words, lines = lines[0].split(), []
        for i in range(0, len(words), 6):
            lines.append(" ".join(words[i:i+6]))
    if not lines or total_dur <= 0:
        return []
    weights = [max(len(l), 8) for l in lines]
    span = max(total_dur - 0.3, 0.5)
    cues, t = [], 0.15
    for line, w in zip(lines, weights):
        dur = span * w / sum(weights)
        cues.append((t, min(t + dur, total_dur - 0.05), line))
        t += dur
    return cues

def wrap_hook(hook):
    hook = hook.strip()
    if "\n" in hook:
        return [l.strip() for l in hook.splitlines() if l.strip()]
    words = hook.split()
    if len(hook) <= 20 or len(words) == 1:
        return [hook]
    n_lines = 3 if len(hook) > 52 else 2
    def splits(words, n):
        if n == 1:
            yield [words]
            return
        for i in range(1, len(words) - n + 2):
            for rest in splits(words[i:], n - 1):
                yield [words[:i]] + rest
    best, best_score = None, None
    for parts in splits(words, n_lines):
        lens = [len(" ".join(p)) for p in parts]
        score = (max(lens) - min(lens)) * 10 - lens[0]  # balanced, longer first line wins ties
        if best_score is None or score < best_score:
            best, best_score = [" ".join(p) for p in parts], score
    return best or [hook]

def hook_font_size(hook):
    n = len(hook.strip())
    return 108 if n <= 20 else 96 if n <= 34 else 88 if n <= 52 else 80 if n <= 72 else 72

def hook_hold_seconds(hook):
    return min(max(0.9 + len(hook.strip()) / 18.0, 2.5), 4.0)

def build_ass(canvas_w, canvas_h, hook, hook_seconds, cues, watermark,
              total_dur, out_path):
    """Typography spec 2026-12-29 (deep research, 1080x1920):
    Hook Anton UPPERCASE, size tiers 96/88/76/68/64 by char count, top edge
    y=300 (clears the strictest published top safe zone), side margins 100
    (max width 880), outline 8, shadow 4, letter-spacing +1.
    Subtitle Plus Jakarta Sans ExtraBold 68px sentence case, side margins
    180 (max width 720, clears the right action rail), bottom edge y=1400
    (MarginV 520, organic safe zone), outline 6, shadow 3, active word
    #FFD400. Watermark same family 38px, MarginV 400."""
    vertical = canvas_h > canvas_w
    hook_lines = wrap_hook(hook) if hook else []
    if vertical:
        hook_size = hook_font_size(hook)
        hook_margin_v, hook_margin_lr = 300, 100
        sub_size, sub_margin_v, sub_margin_lr = 72, 520, 130
        wm_size, wm_margin_v = 38, 400
    else:
        hook_size = 80 if len(hook.strip()) <= 34 else 72
        hook_margin_v, hook_margin_lr = 72, 120
        sub_size, sub_margin_v, sub_margin_lr = 52, 110, 220
        wm_size, wm_margin_v = 32, 48
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {canvas_w}",
        f"PlayResY: {canvas_h}", "WrapStyle: 0", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Hook,Anton,{hook_size},&H00FFFFFF,&H00FFFFFF,&H00000000,"
        f"&H80000000,0,0,0,0,100,100,1,0,1,9,4,8,{hook_margin_lr},{hook_margin_lr},{hook_margin_v},1",
        f"Style: Sub,Plus Jakarta Sans ExtraBold,{sub_size},&H00FFFFFF,&H00FFFFFF,"
        f"&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,2,{sub_margin_lr},{sub_margin_lr},{sub_margin_v},1",
        f"Style: SubWord,Plus Jakarta Sans ExtraBold,{84 if vertical else 60},&H00FFFFFF,&H00FFFFFF,"
        f"&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,2,{sub_margin_lr},{sub_margin_lr},{sub_margin_v},1",
        f"Style: Watermark,Plus Jakarta Sans ExtraBold,{wm_size},&H59FFFFFF,&H59FFFFFF,"
        f"&H59000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,{sub_margin_lr},{sub_margin_lr},{wm_margin_v},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if hook_lines:
        display = [l.upper() for l in hook_lines]
        lines.append(
            f"Dialogue: 0,{ass_time(0)},{ass_time(hook_seconds)},Hook,,0,0,0,,"
            r"{\fscx96\fscy96\t(0,100,\fscx100\fscy100)\fad(0,200)}"
            + r"\N".join(display))
    for cue in cues:
        start, end, text = cue[0], cue[1], cue[2]
        style = cue[3] if len(cue) > 3 else "Sub"
        lines.append(
            f"Dialogue: 1,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,"
            + (text if style == "SubWord" else wrap_subtitle(text.replace("\n", " "))))
    if watermark:
        lines.append(
            f"Dialogue: 2,{ass_time(0)},{ass_time(max(total_dur, 0.1))},"
            r"Watermark,,0,0,0,,{\fad(300,300)}" + watermark.strip())
    Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return hook_lines

# --- Professional output metadata (v2.1) -------------------------------------
TAG_PHRASES = ["rain asmr", "heavy rain", "rainstorm", "rain sounds",
               "no music", "no talking", "cozy rain", "tin roofs",
               "village", "forest", "storm", "kittens", "goslings",
               "geese", "bridge", "river", "walking", "home", "night",
               "thunder", "asmr"]
STOPWORDS = {"the", "a", "an", "in", "on", "of", "to", "through", "with",
             "two", "one", "up", "this", "that", "and", "for"}

def auto_tags(title, hook, subtitle_meta):
    text = f"{title} {hook} {subtitle_meta}".lower()
    tags = [t for t in TAG_PHRASES if t in text]
    for w in re.findall(r"[a-z]+", text):
        if w not in STOPWORDS and len(w) > 3 and w not in tags \
                and not any(w in t.split() for t in tags):
            tags.append(w)
        if len(tags) >= 10:
            break
    return tags[:10]

def _xtra_entry(name, value):
    name_b = name.encode("ascii")
    if isinstance(value, int):
        data = struct.pack(">H", 0x0013) + struct.pack("<q", value)
    else:
        data = struct.pack(">H", 0x0008) + (value + "\0").encode("utf-16-le")
    entry_size = 4 + 4 + len(name_b) + 4 + 4 + len(data)
    return (struct.pack(">I", entry_size) + struct.pack(">I", len(name_b))
            + name_b + struct.pack(">I", 1)
            + struct.pack(">I", len(data) + 4) + data)

def _box(typ, payload):
    return struct.pack(">I", 8 + len(payload)) + typ + payload

def _xmp_packet(title, subtitle_meta, tags, rating):
    esc = lambda t: (t.replace("&", "&amp;").replace("<", "&lt;")
                      .replace(">", "&gt;"))
    items = "".join(f"<rdf:li>{esc(t)}</rdf:li>" for t in tags)
    return ("<?xpacket begin='\ufeff' id='W5M0MpCehiHzreSzNTczkc9d'?>\n"
            "<x:xmpmeta xmlns:x='adobe:ns:meta/'>\n"
            "<rdf:RDF xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'>\n"
            "<rdf:Description rdf:about='' "
            "xmlns:dc='http://purl.org/dc/elements/1.1/'>"
            f"<dc:title><rdf:Alt><rdf:li xml:lang='x-default'>{esc(title)}"
            "</rdf:li></rdf:Alt></dc:title>"
            f"<dc:description><rdf:Alt><rdf:li xml:lang='x-default'>"
            f"{esc(subtitle_meta)}</rdf:li></rdf:Alt></dc:description>"
            f"<dc:subject><rdf:Bag>{items}</rdf:Bag></dc:subject>"
            "</rdf:Description>\n"
            "<rdf:Description rdf:about='' "
            "xmlns:xmp='http://ns.adobe.com/xap/1.0/'>"
            f"<xmp:Rating>{rating}</xmp:Rating></rdf:Description>\n"
            "</rdf:RDF>\n</x:xmpmeta>\n<?xpacket end='w'?>").encode("utf-8")

def _parse_boxes(buf, start, end):
    boxes, i = [], start
    while i + 8 <= end:
        size, typ = struct.unpack(">I4s", buf[i:i+8])
        header = 8
        if size == 1:
            size = struct.unpack(">Q", buf[i+8:i+16])[0]; header = 16
        elif size == 0:
            size = end - i
        if size < header or i + size > end:
            break
        boxes.append((typ, i, size, header))
        i += size
    return boxes

def _adjust_offsets(buf, delta, insert_at):
    """Shift stco/co64 chunk offsets that point past the insertion point."""
    buf = bytearray(buf)
    def walk(start, end):
        for typ, pos, size, header in _parse_boxes(buf, start, end):
            if typ in (b"moov", b"trak", b"mdia", b"minf", b"stbl"):
                walk(pos + header, pos + size)
            elif typ in (b"stco", b"co64"):
                count = struct.unpack(">I", buf[pos+header+4:pos+header+8])[0]
                fmt, step = (">I", 4) if typ == b"stco" else (">Q", 8)
                for k in range(count):
                    off_pos = pos + header + 8 + k * step
                    val = struct.unpack(fmt, buf[off_pos:off_pos+step])[0]
                    if val >= insert_at:
                        buf[off_pos:off_pos+step] = struct.pack(fmt, val + delta)
    walk(0, len(buf))
    return bytes(buf)

def _write_metadata_fallback(path, title, subtitle_meta, tags, rating):
    """Pure-python Xtra (Windows rating/subtitle/tags) + XMP uuid writer,
    used when ExifTool is unavailable. Removes any existing Xtra/XMP."""
    data = Path(path).read_bytes()
    top = _parse_boxes(data, 0, len(data))
    moov = next((b for b in top if b[0] == b"moov"), None)
    if not moov:
        return False
    # Strip existing top-level XMP uuid boxes.
    xmp_uuid = bytes.fromhex("be7acfcb97a942e89c71999491e3afac")
    for typ, pos, size, header in reversed(top):
        if typ == b"uuid" and data[pos+header:pos+header+16] == xmp_uuid:
            data = data[:pos] + data[pos+size:]
    top = _parse_boxes(data, 0, len(data))
    moov = next(b for b in top if b[0] == b"moov")
    _, mpos, msize, mheader = moov
    children = _parse_boxes(data, mpos + mheader, mpos + msize)
    udta = next((b for b in children if b[0] == b"udta"), None)
    xtra = _box(b"Xtra", b"".join([
        _xtra_entry("WM/Category", "; ".join(tags)),
        _xtra_entry("WM/SharedUserRating", 99 if rating >= 5 else
                    [0, 1, 25, 50, 75, 99][max(0, min(5, rating))]),
        _xtra_entry("WM/SubTitle", subtitle_meta)]))
    if udta:
        _, upos, usize, uheader = udta
        for typ, pos, size, header in reversed(
                _parse_boxes(data, upos + uheader, upos + usize)):
            if typ == b"Xtra":
                data = data[:pos] + data[pos+size:]
                usize -= size; msize -= size
        insert_at = upos + usize
        data = data[:insert_at] + xtra + data[insert_at:]
        data = bytearray(data)
        struct.pack_into(">I", data, upos, usize + len(xtra))
        struct.pack_into(">I", data, mpos, msize + len(xtra))
        data = bytes(data)
        delta = len(xtra)
    else:
        udta_box = _box(b"udta", xtra)
        insert_at = mpos + msize
        data = data[:insert_at] + udta_box + data[insert_at:]
        data = bytearray(data)
        struct.pack_into(">I", data, mpos, msize + len(udta_box))
        data = bytes(data)
        delta = len(udta_box)
    if delta:
        data = _adjust_offsets(data, delta, insert_at)
    # XMP uuid box right after moov.
    top = _parse_boxes(data, 0, len(data))
    moov = next(b for b in top if b[0] == b"moov")
    insert_at = moov[1] + moov[2]
    uuid_box = _box(b"uuid", xmp_uuid +
                    _xmp_packet(title, subtitle_meta, tags, rating))
    data = data[:insert_at] + uuid_box + data[insert_at:]
    data = _adjust_offsets(data, len(uuid_box), insert_at)
    Path(path).write_bytes(data)
    return True

def apply_professional_metadata(path, title, subtitle_meta, tags, rating=5):
    """5-star rating + subtitle + tags, no comment. ExifTool if present,
    pure-python fallback otherwise. Returns method used."""
    exiftool = shutil.which("exiftool")
    if exiftool:
        cmd = [exiftool, "-overwrite_original",
               f"-Microsoft:SharedUserRating={99 if rating >= 5 else [0,1,25,50,75,99][max(0,min(5,rating))]}",
               f"-Microsoft:Subtitle={subtitle_meta}",
               f"-Microsoft:Category={'; '.join(tags)}",
               f"-XMP-xmp:Rating={rating}",
               f"-XMP-dc:Title={title}",
               f"-XMP-dc:Description={subtitle_meta}",
               f"-ItemList:Title={title}",
               f"-ItemList:Description={subtitle_meta}",
               f"-ItemList:Keywords={', '.join(tags)}",
               "-ItemList:Comment=", "-XMP-exif:UserComment="]
        if "rain" in title.lower():
            cmd.append("-ItemList:Genre=Rain ASMR")
        elif "asmr" in title.lower():
            cmd.append("-ItemList:Genre=ASMR")
        for t in tags:
            cmd.append(f"-XMP-dc:Subject+={t}")
        cmd.append(str(path))
        r = run(cmd)
        if r.returncode == 0:
            return "exiftool"
    return "python-fallback" if _write_metadata_fallback(
        path, title, subtitle_meta, tags, rating) else "failed"


def build_outro(inputs, durations, W, H, moral, outro_at, seconds, fonts_dir, work_prefix):
    """Drama outro (user rule 2026-12-29): grab a scene frame from the video,
    blur + darken it, center a short moral message, soft synthesized pad
    music underneath. Returns path to the outro mp4 segment."""
    total = sum(durations)
    at = outro_at if outro_at is not None else total * 0.8
    at = min(max(at, 0.1), max(total - 0.1, 0.1))
    acc, src, off = 0.0, inputs[-1], durations[-1] / 2
    for inp, dur in zip(inputs, durations):
        if at <= acc + dur:
            src, off = inp, at - acc
            break
        acc += dur
    frame = Path(str(work_prefix) + "-outro-frame.png")
    r = run(["ffmpeg", "-y", "-ss", f"{off:.3f}", "-i", str(src), "-frames:v", "1",
             "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
             str(frame)])
    if r.returncode != 0:
        raise SystemExit("outro frame grab failed: " + r.stderr[-500:])
    # moral text: balanced wrap, max 3 lines, <=24 chars/line
    words, lines_m, cur = moral.strip().split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 24 and cur:
            lines_m.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: lines_m.append(cur)
    ass = Path(str(work_prefix) + "-outro.ass")
    cy = H // 2
    ass.write_text("\n".join([
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: MoralLabel,Anton,48,&H00D4FF,&H00D4FF,&H00000000,&H80000000,"
        "0,0,0,0,100,100,6,0,1,4,2,5,120,120,0,1",
        f"Style: Moral,Plus Jakarta Sans ExtraBold,{72 if len(lines_m) <= 3 else 64},&H00FFFFFF,&H00FFFFFF,"
        "&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,5,2,5,120,120,0,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        f"Dialogue: 0,{ass_time(0.25)},{ass_time(seconds)},MoralLabel,,0,0,0,,"
        + r"{\fad(350,300)\pos(" + f"{W//2},{cy-150}" + r")}PESAN MORAL",
        f"Dialogue: 0,{ass_time(0.45)},{ass_time(seconds)},Moral,,0,0,0,,"
        + r"{\fad(400,300)\pos(" + f"{W//2},{cy+40}" + r")}" + r"\N".join(lines_m),
    ]) + "\n", encoding="utf-8")
    seg = Path(str(work_prefix) + "-outro.mp4")
    fd = str(fonts_dir).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    ae = str(ass).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    # soft pad: Am chord sines + gentle pluck arpeggio, all synthesized
    pad = [220.0, 261.63, 329.63]
    pluck = [(440.0, 0.15), (523.25, 0.85), (659.25, 1.55), (523.25, 2.25)]
    cmd = ["ffmpeg", "-y", "-loop", "1", "-t", f"{seconds}", "-i", str(frame)]
    for f in pad:
        cmd += ["-f", "lavfi", "-t", f"{seconds}", "-i", f"sine=frequency={f}:sample_rate=48000"]
    for f, _ in pluck:
        cmd += ["-f", "lavfi", "-t", "0.9", "-i", f"sine=frequency={f}:sample_rate=48000"]
    fc = [f"[0:v]gblur=sigma=45,eq=brightness=-0.10:saturation=0.82,"
          f"vignette=PI/4.5,fps=30,ass='{ae}':fontsdir='{fd}',"
          f"fade=t=in:st=0:d=0.35,fade=t=out:st={seconds-0.45:.2f}:d=0.45,format=yuv420p[v]"]
    labels = []
    for i in range(len(pad)):
        fc.append(f"[{1+i}:a]volume=0.62,afade=t=in:d=0.6,afade=t=out:st={seconds-0.8:.2f}:d=0.8[p{i}]")
        labels.append(f"[p{i}]")
    for j, (f, delay) in enumerate(pluck):
        ms = int(delay * 1000)
        fc.append(f"[{1+len(pad)+j}:a]volume=0.95,afade=t=out:st=0.05:d=0.8,"
                  f"adelay={ms}|{ms}[q{j}]")
        labels.append(f"[q{j}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,"
              f"lowpass=f=1400,alimiter=limit=0.7,"
              f"afade=t=out:st={seconds-0.5:.2f}:d=0.5[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
            "-t", f"{seconds}", "-c:v", "libx264", "-profile:v", "high",
            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-ac", "2", str(seg)]
    r = run(cmd)
    if r.returncode != 0:
        raise SystemExit("outro build failed: " + r.stderr[-1500:])
    return seg


def main():
    ap = argparse.ArgumentParser(description="dCupcup v2 video editor")
    ap.add_argument("inputs", nargs="+", help="input clips (1, 2, or more), in upload order")
    ap.add_argument("-o", "--output", help="output file (or folder when rename comes from spec)")
    ap.add_argument("--spec", help="flexible spec: rename === hook === subtitle === watermark")
    ap.add_argument("--spec-file", help="read spec text from a file")
    ap.add_argument("--rename", help="output file name text (slugified)")
    ap.add_argument("--canvas", choices=["vertical", "horizontal", "auto"], default="auto")
    ap.add_argument("--hook", default=None, help="hook text, top center, first seconds")
    ap.add_argument("--hook-seconds", type=float, default=None,
                    help="hook hold seconds (default: auto by hook length, 2.5-4.0)")
    ap.add_argument("--subtitle-text", default=None, help="subtitle text, one cue per line")
    ap.add_argument("--subtitle-srt", help="SRT file with synced cues")
    ap.add_argument("--words-json", help="word timestamps JSON for karaoke subtitles")
    ap.add_argument("--watermark", default=None, help="watermark text / username")
    ap.add_argument("--title", default="", help="output title metadata")
    ap.add_argument("--meta-subtitle", default=None,
                    help="metadata Subtitle field (default: hook text)")
    ap.add_argument("--tags", default=None,
                    help="comma-separated metadata tags (default: auto from title/hook)")
    ap.add_argument("--rating", type=int, default=5,
                    help="star rating metadata 0-5 (default 5)")
    ap.add_argument("--apply-metadata", metavar="FILE",
                    help="only (re)apply professional metadata to an existing file, no re-encode")
    ap.add_argument("--loudness", type=float, default=-14.0, help="target LUFS")
    ap.add_argument("--outro-moral", default=None,
                    help="drama outro: 3s blurred scene frame + moral message text + soft music")
    ap.add_argument("--outro-at", type=float, default=None,
                    help="timestamp (s, concat timeline) of the scene frame for the outro")
    ap.add_argument("--outro-seconds", type=float, default=2.2)
    ap.add_argument("--report", help="write before/after probe report JSON here")
    args = ap.parse_args()

    if args.apply_metadata:
        target = Path(args.apply_metadata)
        title = args.title or target.stem.replace("-", " ").title()
        subtitle_meta = args.meta_subtitle or args.hook or title
        tags = ([t.strip() for t in args.tags.split(",") if t.strip()]
                if args.tags else auto_tags(title, args.hook or "", subtitle_meta))
        method = apply_professional_metadata(target, title, subtitle_meta,
                                             tags, args.rating)
        print(json.dumps({"file": str(target), "title": title,
                          "subtitle": subtitle_meta, "tags": tags,
                          "rating": args.rating, "method": method}, indent=2))
        return
    spec_text = args.spec or ""
    if args.spec_file:
        spec_text = Path(args.spec_file).read_text(encoding="utf-8")
    spec = parse_spec(spec_text)
    rename = args.rename or spec.get("rename", "")
    hook = args.hook if args.hook is not None else spec.get("hook", "")
    subtitle_text = (args.subtitle_text if args.subtitle_text is not None
                     else spec.get("subtitle", ""))
    watermark = args.watermark if args.watermark is not None else spec.get("watermark", "")

    inputs = [Path(p) for p in args.inputs]
    for p in inputs:
        if not p.exists():
            raise SystemExit(f"input not found: {p}")
    before = [summarize(p) for p in inputs]
    total_dur = sum(b["duration_s"] for b in before)

    first_v = before[0]["video"]
    if args.canvas == "vertical" or (args.canvas == "auto" and (first_v["height"] or 0) >= (first_v["width"] or 0)):
        W, H = 1080, 1920
    else:
        W, H = 1920, 1080

    cues, subtitle_mode = [], "none"
    if args.words_json:
        cues, subtitle_mode = cues_from_words(args.words_json), "words-json"
    elif args.subtitle_srt:
        cues, subtitle_mode = parse_srt(args.subtitle_srt), "srt"
    elif subtitle_text:
        cues, subtitle_mode = cues_from_text(subtitle_text, total_dur), "text-proportional"

    if args.output and Path(args.output).suffix.lower() in (".mp4", ".mov", ".mkv"):
        out = Path(args.output)
    else:
        folder = Path(args.output) if args.output else Path.cwd()
        out = folder / slugify(rename or hook or inputs[0].stem)
    out.parent.mkdir(parents=True, exist_ok=True)
    ass_path = out.with_suffix(".ass")
    hold = (min(max(args.hook_seconds, 2.5), 5.0) if args.hook_seconds
            else hook_hold_seconds(hook))
    hook_lines = build_ass(W, H, hook, hold, cues, watermark, total_dur, ass_path)

    filters, labels = [], []
    for i, info in enumerate(before):
        filters.append(
            f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H},fps=30,setsar=1,unsharp=5:5:0.6:5:5:0.0,"
            f"format=yuv420p[v{i}]")
        if info["audio"]:
            filters.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
        else:
            dur = info["duration_s"] or 1
            filters.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur}[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    n = len(inputs)
    if n > 1:
        filters.append("".join(labels) + f"concat=n={n}:v=1:a=1[vc][ac]")
    else:
        filters.append("[v0]null[vc]"); filters.append("[a0]anull[ac]")
    ass_esc = str(ass_path).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    fonts_dir = Path(__file__).resolve().parent.parent / "assets" / "fonts"
    # When run from a temp copy during tests, fall back to the installed skill.
    if not fonts_dir.exists():
        fonts_dir = Path.home() / "workspace/custom-skills/dcupcup/assets/fonts"
    fd_esc = str(fonts_dir).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    filters.append(f"[vc]ass='{ass_esc}':fontsdir='{fd_esc}'[vout]")
    filters.append(f"[ac]loudnorm=I={args.loudness}:TP=-1.5:LRA=11[aout]")

    cmd = ["ffmpeg", "-y"]
    for p in inputs:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", ";".join(filters),
            "-map", "[vout]", "-map", "[aout]",
            "-map_metadata", "-1", "-map_chapters", "-1",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
            "-crf", "18", "-maxrate", "12M", "-bufsize", "24M",
            "-g", "60", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart"]
    title = args.title or rename or hook
    subtitle_meta = args.meta_subtitle or hook or title
    tags = ([t.strip() for t in args.tags.split(",") if t.strip()]
            if args.tags else auto_tags(title, hook, subtitle_meta))
    genre = "Rain ASMR" if "rain" in title.lower() else \
        "ASMR" if "asmr" in title.lower() else ""
    if title:
        cmd += ["-metadata", f"title={title}"]
    if subtitle_meta:
        cmd += ["-metadata", f"description={subtitle_meta}",
                "-metadata", f"synopsis={subtitle_meta}"]
    if tags:
        cmd += ["-metadata", f"keywords={', '.join(tags)}"]
    if genre:
        cmd += ["-metadata", f"genre={genre}"]
    main_out = out.with_suffix(".main.mp4") if args.outro_moral else out
    cmd += [str(main_out)]
    r = run(cmd)
    if r.returncode != 0:
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit("ffmpeg encode failed")

    if args.outro_moral:
        seg = build_outro(inputs, [b["duration_s"] for b in before], W, H,
                          args.outro_moral, args.outro_at, args.outro_seconds,
                          fonts_dir, out.with_suffix(""))
        r = run(["ffmpeg", "-y", "-i", str(main_out), "-i", str(seg),
                  "-filter_complex",
                  "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
                  "-map", "[v]", "-map", "[a]", "-map_metadata", "-1",
                  "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
                  "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-g", "60",
                  "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                  "-color_trc", "bt709", "-colorspace", "bt709",
                  "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                  "-metadata", f"title={title}",
                  "-metadata", f"description={subtitle_meta}",
                  "-metadata", f"synopsis={subtitle_meta}",
                  "-metadata", f"keywords={', '.join(tags)}",
                  "-movflags", "+faststart", str(out)])
        if r.returncode != 0:
            print(r.stderr[-3000:], file=sys.stderr)
            raise SystemExit("outro concat failed")
        main_out.unlink(missing_ok=True)
    meta_method = apply_professional_metadata(out, title, subtitle_meta,
                                              tags, args.rating)
    after = summarize(out)
    parsed = {"rename": rename, "hook": hook, "hook_lines": hook_lines,
              "hook_font_px": hook_font_size(hook) if hook else None,
              "hook_hold_s": round(hold, 2) if hook else None,
              "subtitle_mode": subtitle_mode, "subtitle_cues": len(cues),
              "outro_moral": args.outro_moral or None,
              "watermark": watermark,
              "file_metadata": {"title": title, "subtitle": subtitle_meta,
                                "tags": tags, "rating_stars": args.rating,
                                "comment": None, "method": meta_method}}
    report = {"canvas": f"{W}x{H}", "clips": n, "output": str(out),
              "parsed_spec": parsed, "before": before, "after": after,
              "disclosure_checklist": [
                  "YouTube: Studio > Attributes > AI use = Yes (realistic AI)",
                  "Facebook/Instagram: Add AI label toggle before Share",
                  "TikTok: More options > AI-generated content = On",
                  "Caption must not claim the footage is a real recording"]}
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"canvas": f"{W}x{H}", "clips": n, "output": str(out),
                      "parsed_spec": parsed}, indent=2))
    print(f"OK {out} {W}x{H} duration={after['duration_s']}s tags={after['format_tags']}")

if __name__ == "__main__":
    main()
