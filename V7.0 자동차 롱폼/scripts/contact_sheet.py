#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""소스 영상 컨택트시트 — 일정 간격으로 프레임을 뽑아 격자 이미지로 만든다.

받은 롱폼/숏폼에서 '몇 초에 어떤 장면이 있는지' 한눈에 보고, 대본 문장마다 맞는 구간을
골라 map.json 의 {"src","start","dur"} 로 지정하기 위한 도구.

격자 칸 번호(왼→오, 위→아래, 0부터) i 의 시각 = (시트번호*칸수 + i) * interval 초.
각 시트 옆에 같은 이름의 .txt 로 칸별 시각표를 남긴다.

CLI:
  python contact_sheet.py <OUT_dir>                       # source/*.mp4 전부, 간격 자동
  python contact_sheet.py <OUT_dir> --only youtube_abc123 --interval 10
결과: OUT/sheets/<stem>_<k>.jpg (+ .txt)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

COLS, ROWS = 6, 5           # 한 시트 30칸
VID_EXT = (".mp4", ".mkv", ".webm", ".mov", ".m4v")


def _dur(p: Path) -> float:
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _auto_interval(d: float) -> int:
    # 시트 2~3장 안에 들어오게: 짧은 숏폼은 촘촘히, 긴 롱폼은 듬성듬성
    for iv in (2, 3, 5, 10, 15, 20, 30, 45, 60):
        if d / iv <= COLS * ROWS * 3:
            return iv
    return 90


def sheet(src: Path, out_dir: Path, interval: int | None):
    d = _dur(src)
    if d <= 0:
        print("skip %s (길이 못 읽음)" % src.name)
        return
    iv = interval or _auto_interval(d)
    per = COLS * ROWS
    n = int(d // iv) + 1
    sheets = (n + per - 1) // per
    out_dir.mkdir(parents=True, exist_ok=True)
    for k in range(sheets):
        t0 = k * per * iv
        dst = out_dir / ("%s_%d.jpg" % (src.stem, k))
        # -ss 로 시트 시작점까지 이동 → 정확히 iv 초마다 '그 시각의 프레임'을 골라 격자로.
        # (fps=1/iv 는 각 구간의 '가운데' 프레임을 내보내 칸 시각이 iv/2 만큼 밀린다 — 실제로 겪은 문제)
        cmd = [toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-ss", str(t0), "-i", str(src),
               "-t", str(per * iv), "-vf",
               "select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,%.2f)',"
               "scale=320:180:force_original_aspect_ratio=decrease,"
               "pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=%dx%d:padding=4:color=black" % (iv - 0.02, COLS, ROWS),
               "-frames:v", "1", "-q:v", "4", str(dst)]
        subprocess.run(cmd, check=False)
        legend = ["%s  sheet %d  (간격 %ds, %d열x%d행)" % (src.name, k, iv, COLS, ROWS)]
        for i in range(per):
            t = t0 + i * iv
            if t > d:
                break
            legend.append("칸%02d (%d행%d열) = %d:%02d (%ds)" % (i, i // COLS + 1, i % COLS + 1, t // 60, t % 60, t))
        dst.with_suffix(".txt").write_text("\n".join(legend), encoding="utf-8")
        print("ok  %s  (%d:%02d~, 간격 %ds)" % (dst.name, t0 // 60, t0 % 60, iv))


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--only", default=None, help="source 의 파일 stem 하나")
    ap.add_argument("--interval", type=int, default=None, help="프레임 간격(초). 없으면 자동")
    a = ap.parse_args()
    out = Path(a.out_dir)
    srcs = sorted(f for f in (out / "source").iterdir()
                  if f.suffix.lower() in VID_EXT and (not a.only or f.stem == a.only))
    for f in srcs:
        sheet(f, out / "sheets", a.interval)


if __name__ == "__main__":
    _main()
