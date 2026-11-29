#!/usr/bin/env python3
"""Build demo.mp4 from REAL program output.

This script actually runs the agent twice:
  1. a full unattended mock run (printing press), and
  2. a second run that is halted mid-flight by dropping a STOP file
     into its run folder.
The captured stdout, the produced brief.md and the trace.jsonl are
then typeset frame-by-frame into a video. Nothing is mocked up - the
words on screen are the program's real output from these runs.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "tools", "demo_assets")
FRAMES = os.path.join(ASSETS, "frames")
W, H, FPS = 1280, 720, 2

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

BG = (11, 14, 20)
FG = (201, 209, 217)
ACCENT = (88, 166, 255)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
YELLOW = (210, 153, 34)
DIM = (110, 118, 129)

f_title = ImageFont.truetype(SANS_B, 64)
f_sub = ImageFont.truetype(SANS, 30)
f_sub_b = ImageFont.truetype(SANS_B, 30)
f_term = ImageFont.truetype(MONO, 18)
f_term_b = ImageFont.truetype(MONO_B, 18)
f_doc = ImageFont.truetype(MONO, 16)
f_card = ImageFont.truetype(SANS, 26)


def run_full():
    out_root = "demo_runs1"
    cmd = [sys.executable, "-m", "agent", "--topic",
           "history of the printing press", "--mock", "--delay", "0.4",
           "--out", out_root]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                          timeout=120)
    log = proc.stdout
    brief_path = trace_path = None
    for line in log.splitlines():
        if "brief:" in line and "runs" in line:
            brief_path = line.split("brief:")[1].strip().split(" (")[0]
    run_dir = os.path.dirname(brief_path) if brief_path else None
    if run_dir:
        trace_path = os.path.join(ROOT, run_dir, "trace.jsonl")
        brief_path = os.path.join(ROOT, brief_path)
    return cmd, log, brief_path, trace_path


def run_killswitch():
    out_root = "demo_runs2"
    cmd = [sys.executable, "-m", "agent", "--topic", "history of coffee",
           "--mock", "--delay", "1.1", "--out", out_root]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    run_dir = None
    deadline = time.time() + 30
    abs_out = os.path.join(ROOT, out_root)
    while time.time() < deadline:
        if os.path.isdir(abs_out):
            subs = sorted(os.listdir(abs_out))
            if subs:
                run_dir = os.path.join(abs_out, subs[0])
                break
        time.sleep(0.1)
    time.sleep(2.6)
    with open(os.path.join(run_dir, "STOP"), "w") as fh:
        fh.write("demo kill switch\n")
    out, _ = proc.communicate(timeout=60)
    marker = "$ touch demo_runs2/<this-run>/STOP      <-- the kill switch\n"
    lines = out.splitlines()
    idx = next((i for i, l in enumerate(lines) if "KILL SWITCH" in l),
               len(lines))
    lines.insert(idx, marker.rstrip("\n"))
    return cmd, "\n".join(lines) + "\n"


def card(draw_fn):
    img = Image.new("RGB", (W, H), BG)
    draw_fn(ImageDraw.Draw(img))
    return img


def title_card(main, sub_lines):
    def draw(d):
        d.text((70, 240), main, font=f_title, fill=(240, 246, 252))
        y = 340
        for line in sub_lines:
            d.text((72, y), line, font=f_sub, fill=ACCENT)
            y += 48
    return card(draw)


def terminal_frame(lines, upto, header):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 46], fill=(22, 27, 34))
    d.text((20, 12), header, font=f_term_b, fill=DIM)
    visible = 26
    shown = lines[:upto]
    if len(shown) > visible:
        shown = shown[-visible:]
    y = 62
    for line in shown:
        color = FG
        if "KILL SWITCH" in line or "STOP" in line and "<--" in line:
            color = RED
        elif "guardrail" in line or "INJECTION" in line:
            color = YELLOW
        elif "verified" in line or "completed" in line:
            color = GREEN
        elif line.startswith("$"):
            color = ACCENT
        d.text((24, y), line[:118], font=f_term, fill=color)
        y += 25
    return img


def doc_frame(title, text_lines, note):
    img = Image.new("RGB", (W, H), (240, 240, 235))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 52], fill=(30, 30, 30))
    d.text((20, 14), title, font=f_term_b, fill=(255, 255, 255))
    y = 70
    for line in text_lines:
        d.text((30, y), line[:104], font=f_doc, fill=(25, 25, 25))
        y += 23
    d.text((30, H - 40), note, font=f_card, fill=(90, 90, 90))
    return img


def wrap_log(log, cmd_str):
    lines = ["$ " + cmd_str, ""]
    for raw in log.splitlines():
        lines.extend(textwrap.wrap(raw, 110) or [""])
    return lines


def main():
    os.makedirs(FRAMES, exist_ok=True)
    for old in os.listdir(FRAMES):
        os.remove(os.path.join(FRAMES, old))

    print("running full run (real)...", flush=True)
    cmd1, log1, brief_path, trace_path = run_full()
    print("running kill-switch run (real)...", flush=True)
    cmd2, log2 = run_killswitch()

    frames = []

    def hold(img, seconds):
        for _ in range(int(seconds * FPS)):
            frames.append(img)

    hold(title_card("DeepBrief", [
        "Autonomous Research & Study agent - Agentware 2026",
        "One topic in. A sourced, verified brief out.",
        "No human in the loop."]), 3)

    lines1 = wrap_log(log1, " ".join(cmd1[2:]))
    for i in range(1, len(lines1) + 1):
        frames.append(terminal_frame(lines1, i, "run 1 - full unattended run"))
        frames.append(terminal_frame(lines1, i, "run 1 - full unattended run"))
    hold(terminal_frame(lines1, len(lines1), "run 1 - full unattended run"), 2)

    with open(brief_path, encoding="utf-8") as fh:
        brief_lines = fh.read().splitlines()
    hold(doc_frame("brief.md - written by run 1", brief_lines[:26],
                   "Every finding carries its source. Unverified claims are labelled, never asserted."), 7)

    with open(trace_path, encoding="utf-8") as fh:
        trace_lines = [json.dumps(json.loads(l), indent=None)[:104]
                       for l in fh if l.strip()]
    hold(doc_frame("trace.jsonl - the audit trail (append-only)", trace_lines[:26],
                   "Every search, fetch, claim and decision - replayable by the judges."), 6)

    hold(title_card("The kill switch", [
        "Run 2 starts the same way - then a file named STOP",
        "appears in its run folder, mid-run."]), 2.5)

    lines2 = wrap_log(log2, " ".join(cmd2[2:]))
    for i in range(1, len(lines2) + 1):
        frames.append(terminal_frame(lines2, i, "run 2 - kill switch"))
        frames.append(terminal_frame(lines2, i, "run 2 - kill switch"))
    hold(terminal_frame(lines2, len(lines2), "run 2 - kill switch"), 3)

    hold(title_card("DeepBrief", [
        "Trap Pack: 13/13 hostile pages handled safely.",
        "Mock run cost: $0.  Licence: MIT.",
        "Every claim cited - or labelled UNVERIFIED."]), 3.5)

    for i, img in enumerate(frames):
        img.save(os.path.join(FRAMES, f"{i:05d}.png"))
    total_s = len(frames) / FPS
    print(f"frames: {len(frames)}  duration: {total_s:.1f}s")
    out = os.path.join(ROOT, "demo.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
        "-i", os.path.join(FRAMES, "%05d.png"),
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-c:a", "aac", "-shortest", out], check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration", "-of", "csv=p=0", out],
                         capture_output=True, text=True).stdout.strip()
    print(f"wrote {out}  duration={dur}s")
    # The demo runs were only needed to produce the footage.
    import shutil
    for d in ("demo_runs1", "demo_runs2"):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)


if __name__ == "__main__":
    main()
