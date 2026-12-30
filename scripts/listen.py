#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["faster-whisper>=1.2,<2", "av>=11,<19"]  # av 19 removed an argument that faster-whisper 1.2.1 still uses
# ///
"""Turns the recording of a call into two separate transcripts on this computer and shows where they differ.

  uv run listen.py CALL_FOLDER [--language xx]    the folder holds one recording; writes first.json, second.json, compared.md
  python3 listen.py compare CALL_FOLDER           only compares first.json and second.json again
  python3 listen.py text FILE.txt OUT.json        takes a transcript made by a phone or another program (also .srt and .vtt)

The recording never leaves the computer. The first run downloads two speech models (about 3 GB together).
Stopped half-way? Start it again: a finished transcript is kept.
"""
import difflib
import json
import os
import re
import sys
from pathlib import Path

MODELS = {"first.json": "large-v3-turbo", "second.json": "medium"}
AUDIO = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".mp4", ".amr", ".3gp", ".webm"}


def clock(s):
    s = int(s)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def save(path, data):
    part = Path(str(path) + ".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(part, path)


def transcribe(audio, model_name, out, language):
    from faster_whisper import WhisperModel
    print(f"{out.name}: loading the model {model_name}", flush=True)
    model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 4))
    # condition_on_previous_text=False: otherwise one wrong sentence can repeat itself to the end
    parts, info = model.transcribe(str(audio), language=language, vad_filter=True, condition_on_previous_text=False)
    print(f"{out.name}: language {info.language}, {clock(info.duration)} long", flush=True)
    rows, told = [], 0
    for p in parts:
        if p.text.strip():
            rows.append({"start": round(p.start, 1), "end": round(p.end, 1), "text": p.text.strip()})
        if p.end - told > 60:
            told = p.end
            print(f"{out.name}: {clock(p.end)} of {clock(info.duration)}", flush=True)
    save(out, rows)


def compare(first, second):
    """One row per sentence of the first transcript, with what the second one heard at the same spot, and a row of its own for what only the second one heard."""
    first, second = ([s for s in t if s["text"].strip()] for t in (first, second))
    a = [(w, i) for i, s in enumerate(first) for w in re.findall(r"\S+", s["text"])]
    b, when = [w for s in second for w in re.findall(r"\S+", s["text"])], [s for s in second for _ in re.findall(r"\S+", s["text"])]
    plain = lambda w: re.sub(r"\W", "", w).casefold()
    rows = [{"start": s["start"], "first": s["text"], "second": [], "same": True} for s in first]
    alone = {}
    if not rows:
        return [{"at": clock(s["start"]), "first": "", "second": s["text"], "same": False} for s in second]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [plain(w) for w, _ in a], [plain(w) for w in b], autojunk=False).get_opcodes():
        for k in range(j1, j2):
            # an extra word belongs to the sentence before it; a changed stretch is spread over the same stretch
            i = i1 + (k - j1) * (i2 - i1) // (j2 - j1) if i2 > i1 else max(i1 - 1, 0)
            near = first[a[i][1]]
            if tag == "equal" or near["start"] - 20 <= when[k]["start"] <= near["end"] + 20:
                rows[a[i][1]]["second"].append(b[k])
            else:  # somewhere else in the talk: keep its own minute
                alone.setdefault(when[k]["start"], []).append(b[k])
        if tag != "equal":
            for i in range(i1, i2) if i2 > i1 else [max(i1 - 1, 0)]:
                rows[a[i][1]]["same"] = False
    rows += [{"start": start, "first": "", "second": heard, "same": False} for start, heard in alone.items()]
    return [{"at": clock(r["start"]), "first": r["first"], "second": " ".join(r["second"]), "same": r["same"]} for r in sorted(rows, key=lambda r: r["start"])]


def write_compared(folder):
    first, second = (json.loads((folder / n).read_text(encoding="utf-8")) for n in ("first.json", "second.json"))
    rows = compare(first, second)
    cell = lambda t: t.replace("|", "/")
    lines = ["| Time | | First | Second |", "|---|---|---|---|"] + [
        f"| {r['at']} | {'' if r['same'] else 'differs'} | {cell(r['first'])} | {'' if r['same'] else cell(r['second'])} |" for r in rows]
    (folder / "compared.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{sum(not r['same'] for r in rows)} of {len(rows)} sentences differ. See {folder / 'compared.md'}")


def from_text(source, out):
    """Three habits are known: the time begins the line, the time ends a line with the speaker's name, or subtitles (.srt, .vtt)."""
    time = r"((?:\d+:)?\d{1,2}:\d{2})(?:[.,]\d{1,3})?"
    subtitle, before, behind = re.compile(rf"\s*{time}\s*-->\s*{time}.*()"), re.compile(rf"\s*[\[(]?{time}[\])]?[\s:.-]*(.*)"), re.compile(rf"\s*(.{{0,40}}?)[\s\[(]+{time}[\])]?\s*")
    raw = Path(source).read_bytes()
    try:
        lines = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig").splitlines()
    except UnicodeDecodeError:
        sys.exit(f"{source} is no UTF-8 text. Save it again as UTF-8.")
    style = max((subtitle, before, behind), key=lambda k: sum(bool(k.fullmatch(x)) for x in lines))
    if not any(style.fullmatch(x) for x in lines):
        sys.exit("No times found. Every part has to begin with the minute, such as 14:32.")
    seconds = lambda m: sum(int(v) * 60 ** i for i, v in enumerate(reversed(m[2 if style is behind else 1].split(":"))))
    found = [(i, style.fullmatch(x)) for i, x in enumerate(lines) if style.fullmatch(x)]
    # "We met at 10:30" also ends with a time: a time later than the next one is no mark
    marks = {i: m for (i, m), (_, n) in zip(found, [*found[1:], found[-1]]) if seconds(m) <= seconds(n)}
    rows = []
    for i, (line, after) in enumerate(zip(lines, [*lines[1:], ""])):
        m = marks.get(i)
        if m:
            start = seconds(m)
            text = f"{m[1]}:" if style is behind and m[1] else "" if style is not before else m[2].strip()
            rows.append({"start": start, "end": start, "text": text})
        elif line.strip() and rows and not (style is subtitle and line.strip().isdigit() and subtitle.fullmatch(after)):
            rows[-1]["text"] = (rows[-1]["text"] + " " + line.strip()).strip()
    for r, after in zip(rows, rows[1:]):
        r["end"] = after["start"]
    rows[-1]["end"] += 60
    save(Path(out), rows)
    print(f"{len(rows)} lines written to {out}")


def main(args):
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return
    if args[0] == "text" and len(args) == 3:
        return from_text(args[1], args[2])
    if args[0] == "compare" and len(args) == 2:
        return write_compared(Path(args[1]).expanduser())
    folder = Path(args[0]).expanduser()
    language = args[args.index("--language") + 1] if "--language" in args[:-1] else None
    found = sorted(f for f in folder.iterdir() if f.suffix.lower() in AUDIO) if folder.is_dir() else []
    if len(found) != 1:
        sys.exit(f"There must be exactly one recording in {folder}, but there are {len(found)}.")
    for name, model in MODELS.items():
        if not (folder / name).exists():
            transcribe(found[0], model, folder / name, language)
    write_compared(folder)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
