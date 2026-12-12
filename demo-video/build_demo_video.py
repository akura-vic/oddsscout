#!/usr/bin/env python3
"""Build the OddsScout demo video from the real demo run log.

Frames are terminal-style cards rendered from logs/demo-day2.log (the
actual --with-model run), narration via /opt/hatch/bin/tts, subtitles
burned in with ffmpeg. Output: goals/dorahacks/files/cortensor/.
"""
import json
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "demo-video"
FINAL = ROOT.parent / "files" / "cortensor" / "oddsscout-demo.mp4"
LOG = (ROOT / "logs" / "demo-day2.log").read_text()

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1920, 1080
BG, FG, DIM, ACCENT = (13, 17, 23), (230, 237, 243), (139, 148, 158), (63, 185, 80)


def section(start_marker, end_marker=None):
    i = LOG.index(start_marker)
    j = LOG.index(end_marker, i) if end_marker else len(LOG)
    return [ln.rstrip() for ln in LOG[i:j].strip().splitlines() if ln.strip()]


SEGMENTS = [
    ("s1", "OddsScout", "Free-contest win-odds scout · OpenMinion 0.1 · Cortensor Hackathon #5",
     ["$ python scripts/demo.py --with-model",
      "",
      "win odds = paid places / participants",
      "enter the contests you can actually win,",
      "not the ones with the biggest headline pool"],
     "This is OddsScout, a small agent built on the OpenMinion zero point one "
     "Python SDK for Cortensor Hackathon number five. It solves a real daily "
     "problem: which free contests are actually worth entering? Not the "
     "biggest prize pool — the best win odds: paid places divided by participants."),
    ("s2", "[1/4] Model extraction", "unstructured announcement -> schema-validated fields",
     section("[1/4]", "[2/4]"),
     "Step one: a real model extracts structured fields from an unstructured "
     "announcement. The model runs locally through Ollama — Qwen two point "
     "five, one point five billion parameters — with zero credentials. It "
     "pulls out the fee, prize pool, paid places, participants and deadline, "
     "and the result is schema-validated."),
    ("s3", "[2/4] Ranking + filters", "deterministic code; the model never does arithmetic",
     section("[2/4]", "[3/4]"),
     "Step two: deterministic code ranks and filters. Tiny Sticker Jam: five "
     "places, eighty participants, six point two five percent. The "
     "five-thousand-dollar Mega Logo Lottery? One place, forty thousand "
     "participants — filtered out. Paid, closed, below-threshold and "
     "already-entered contests are dropped, each with a reason. In our "
     "spike the model hallucinated a win rate and credited a tool, so every "
     "number here is computed by tested code."),
    ("s4", "[3/4] Model brief", "explanation from pre-computed numbers only",
     section("[3/4]", "[4/4]"),
     "Step three: the model writes the brief, but only from pre-computed "
     "numbers it is told not to change. Extraction and explanation are "
     "model work; every probability is exact."),
    ("s5", "[4/4] Approval gate + dedup", "dangerous=True tool behind the human approval callback",
     [ln for ln in section("[4/4]") if not ln.startswith("Done in")],
     "Step four: marking the top pick as entered is a dangerous tool, "
     "routed through OpenMinion's human approval callback. Nothing is "
     "written until the human approves. Then a re-scan proves the ledger "
     "dedup works: the contest just entered is now dropped as already "
     "entered, across runs."),
    ("s6", "OddsScout", "github.com/akura-vic/oddsscout",
     ["7 unit tests · spike record (SPIKE.md)",
      "notes/BUILDING_BLOCKS.md — bugs with reproduction steps",
      "notes/WHAT_WE_LEARNED.md — actionable product feedback",
      "",
      "model extracts & explains · code computes · human approves writes"],
     "The repo includes seven unit tests, the spike record, and our Building "
     "Blocks and What We Learned notes — including three reproduced rough "
     "edges: a NO_PROXY parsing crash, freshness-classifier misrouting, and "
     "structured-output replies being discarded. OddsScout: enter the "
     "contests you can actually win."),
]


def wrap_lines(lines, width=88):
    out = []
    for ln in lines:
        if len(ln) <= width:
            out.append(ln)
        else:
            indent = ln[: len(ln) - len(ln.lstrip())]
            out += textwrap.wrap(ln, width, subsequent_indent=indent + "  ",
                                 break_long_words=False, break_on_hyphens=False)
    return out


def render_frame(name, title, subtitle, lines):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    d.text((90, 70), title, font=ImageFont.truetype(SANS_B, 64), fill=FG)
    d.text((90, 155), subtitle, font=ImageFont.truetype(MONO, 34), fill=DIM)
    lines = wrap_lines(lines)[:22]
    size = 33 if len(lines) <= 16 else 29
    font = ImageFont.truetype(MONO, size)
    y = 250
    for ln in lines:
        color = ACCENT if ln.startswith("[") or ln.startswith("$") else FG
        if "dropped:" in ln:
            color = DIM
        d.text((90, y), ln, font=font, fill=color)
        y += size + 13
    path = OUT_DIR / f"{name}.png"
    img.save(path)
    return path


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print("FAILED:", " ".join(map(str, cmd[:6])), "\n", r.stderr[-2000:])
        sys.exit(1)
    return r


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "json", str(path)])
    return float(json.loads(r.stdout)["format"]["duration"])


def srt_time(t):
    return f"{int(t//3600):02d}:{int(t%3600//60):02d}:{t%60:06.3f}".replace(".", ",")


STYLE = ("FontSize=13,FontName=DejaVu Sans,PrimaryColour=&HFFFFFF,"
         "OutlineColour=&H99000000,BorderStyle=1,Outline=2,Shadow=0,"
         "Alignment=2,MarginV=40")

seg_files = []
for name, title, subtitle, lines, narration in SEGMENTS:
    frame = render_frame(name, title, subtitle, lines)
    audio = OUT_DIR / f"{name}.mp3"
    if not audio.exists():
        run(["/opt/hatch/bin/tts", "speak", "--output", str(audio),
             "--language", "en", "--text-stdin"], input=narration)
    dur = duration(audio) + 1.2
    # subtitles: split narration into ~2 sentence cues
    sentences = [s.strip() + "." for s in narration.replace(" — ", ", ").split(". ") if s.strip()]
    cues, t = [], 0.4
    per = (dur - 0.8) / max(len(sentences), 1)
    for s in sentences:
        cues.append((t, t + per, s))
        t += per
    srt = OUT_DIR / f"{name}.srt"
    srt.write_text("".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{txt}\n\n"
                           for i, (a, b, txt) in enumerate(cues, 1)))
    seg = OUT_DIR / f"{name}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", str(dur),
         "-i", str(frame), "-i", str(audio),
         "-filter_complex",
         f"[0:v]subtitles={name}.srt:force_style='{STYLE}'[v];"
         f"[1:a]apad,atrim=0:{dur}[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-r", "30", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest",
         str(seg)], cwd=OUT_DIR)
    seg_files.append(seg)
    print(name, f"{dur:.1f}s")

listfile = OUT_DIR / "list.txt"
listfile.write_text("".join(f"file '{p.name}'\n" for p in seg_files))
FINAL.parent.mkdir(parents=True, exist_ok=True)
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", str(listfile), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
     "-c:a", "aac", "-ar", "48000", str(FINAL)])
print("FINAL:", FINAL, f"{duration(FINAL):.1f}s")
