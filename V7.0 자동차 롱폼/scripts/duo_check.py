# -*- coding: utf-8 -*-
"""VS(duo3d) 화면 검수 시트 (2026-10-27 사용자 지시 — 라벨과 다른 차가 나오면 안 된다).
VS 장면마다 왼쪽(bg)·오른쪽(bg2) 클립에서 시작·중간·끝 3프레임을 뽑아 라벨과 함께 한 줄로 놓은 시트를 만든다.
  python duo_check.py <OUT>   → OUT/_check/duo_check.jpg  (한 장면 = 한 줄: [라벨L] L1 L2 L3 | R1 R2 R3 [라벨R])
라벨 글자는 그림 위에 쓰지 않고 파일 옆 duo_check.txt 에 장면 번호와 함께 적는다(ffmpeg 한글 폰트 문제 회피).
반드시 눈으로 한 줄씩 확인하고, 틀린 쪽은 FIX 로 그 차만 나오는 구간을 고정하거나 프레임 캡처 이미지로 바꾼다."""
import json
import os
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
FP = os.path.expanduser("~/ffmpeg/bin/ffprobe.exe")
DST = OUT / "_check"
DST.mkdir(exist_ok=True)


def dur(p):
    try:
        return float(subprocess.check_output([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))
    except Exception:
        return 0.0


def grab(p, t, out):
    subprocess.run([FF, "-v", "error", "-y", "-ss", "%.2f" % t, "-i", str(p), "-frames:v", "1",
                    "-vf", "scale=320:180", str(out)], stderr=subprocess.DEVNULL)


d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
rows, lines = [], []
for s in d["scenes"]:
    m = s.get("media") or {}
    if m.get("kind") != "duo3d":
        continue
    v = m.get("vars") or {}
    sides = [OUT / m.get("bg", ""), OUT / m.get("bg2", "")]
    imgs = []
    for k, p in enumerate(sides):
        L = dur(p) if p.is_file() else 0
        for j, f in enumerate((0.15, 0.5, 0.85)):
            o = DST / ("d%03d_%d%d.jpg" % (s["id"], k, j))
            if L:
                grab(p, L * f, o)
            imgs.append(o)
    row = DST / ("row_%03d.jpg" % s["id"])
    ins = []
    for o in imgs:
        ins += ["-i", str(o)]
    subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", "hstack=inputs=%d" % len(imgs), str(row)],
                   stderr=subprocess.DEVNULL)
    rows.append(row)
    lines.append("%d행  장면 %d : 왼쪽 '%s' (%s)  |  오른쪽 '%s' (%s)" % (
        len(rows), s["id"], v.get("left_label", ""), m.get("bg", ""), v.get("right_label", ""), m.get("bg2", "")))
if rows:
    ins = []
    for r in rows:
        ins += ["-i", str(r)]
    subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", "vstack=inputs=%d" % len(rows),
                    str(DST / "duo_check.jpg")], stderr=subprocess.DEVNULL)
(DST / "duo_check.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print("시트:", DST / "duo_check.jpg")
