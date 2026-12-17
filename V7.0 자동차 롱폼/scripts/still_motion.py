#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정지 이미지 → 느린 켄번스(또는 고정) 1920x1080 30fps 무음 mp4 (팡피디 V2.1).

사용자 지시(2026-10-25): 쓰는 이미지(소스 캡처·공식 홈페이지 캡처·구글 이미지·생성 이미지)는
**그대로 쓸 때 약간의 확대·축소·좌우·상하 이동을 천천히** 준다. 필요하면 애니메이션 없이 고정도 가능.
결과를 OUT/footage/<clip>.mp4 로 내보내면 scenes.json 의 footage 파이프라인(prepare_footage.py)에 그대로 꽂힌다.

모션(느리게):
  zoom_in(기본) / zoom_out / pan_l / pan_r / pan_u / pan_d / static(고정)

CLI:
  python still_motion.py <OUT> --img stills/battery.png --clip battery --dur 5.0 [--move zoom_in] [--zoom 1.12]
  python still_motion.py <OUT> --img 캡처/site1.jpg --clip hyundai_site --dur 4 --move pan_r
  → OUT/footage/<clip>.mp4   (dur 초, 무음)
--img 는 OUT 기준 상대경로 또는 절대경로. --dur 은 보통 그 씬 TTS 길이와 같게.
"""

from __future__ import annotations
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

W, H, FPS = 1920, 1080, 30
# 업스케일 여유(줌/팬 시 가장자리가 비지 않게). 2배면 1.12배 줌·끝단 팬까지 충분.
UP = 2


def build_vf(move: str, dur: float, zoom: float) -> str:
    frames = max(1, int(round(dur * FPS)))
    base = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d," % (W * UP, H * UP, W * UP, H * UP)
    if move == "static":
        return "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d,format=yuv420p" % (W, H, W, H, FPS)
    # zoompan 은 입력 한 장(-loop 1)에 d 프레임을 깐다. 's' 로 출력 크기를 1920x1080 로 고정.
    zmax = max(1.01, zoom)
    cx = "iw/2-(iw/zoom/2)"
    cy = "ih/2-(ih/zoom/2)"
    if move == "zoom_in":
        z = "min(zoom+%.6f,%.4f)" % ((zmax - 1.0) / frames, zmax)
        x, y = cx, cy
    elif move == "zoom_out":
        z = "if(eq(on,0),%.4f,max(zoom-%.6f,1.0))" % (zmax, (zmax - 1.0) / frames)
        x, y = cx, cy
    else:
        z = "%.4f" % zmax  # 팬은 살짝 줌 고정 + 가장자리로 이동
        span_x = "(iw-iw/zoom)"
        span_y = "(ih-ih/zoom)"
        prog = "on/%d" % frames
        if move == "pan_l":
            x, y = "%s*(1-%s)" % (span_x, prog), cy
        elif move == "pan_r":
            x, y = "%s*%s" % (span_x, prog), cy
        elif move == "pan_u":
            x, y = cx, "%s*(1-%s)" % (span_y, prog)
        elif move == "pan_d":
            x, y = cx, "%s*%s" % (span_y, prog)
        else:
            raise SystemExit("알 수 없는 --move: %s" % move)
    zp = "zoompan=z='%s':x='%s':y='%s':d=%d:s=%dx%d:fps=%d" % (z, x, y, frames, W, H, FPS)
    return base + zp + ",format=yuv420p"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--img", required=True, help="OUT 기준 또는 절대 경로의 이미지")
    ap.add_argument("--clip", required=True, help="footage/<clip>.mp4 로 저장할 이름(scenes.json 의 media.clip)")
    ap.add_argument("--dur", type=float, required=True, help="초(보통 그 씬 TTS 길이)")
    ap.add_argument("--move", default="zoom_in",
                    choices=["zoom_in", "zoom_out", "pan_l", "pan_r", "pan_u", "pan_d", "static"])
    ap.add_argument("--zoom", type=float, default=1.28, help="최대 줌 배율(2026-10-25: 1.12 는 너무 느려 정지 화면처럼 보임 → 기본 1.28)")
    ap.add_argument("--dst", default=None, help="기본 OUT/footage/<clip>.mp4")
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    img = Path(a.img) if Path(a.img).is_absolute() else out / a.img
    if not img.is_file():
        raise SystemExit("이미지 없음: %s" % img)
    dst = Path(a.dst) if a.dst else out / "footage" / ("%s.mp4" % a.clip)
    dst.parent.mkdir(parents=True, exist_ok=True)
    vf = build_vf(a.move, a.dur, a.zoom)
    cmd = [toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-loop", "1", "-i", str(img),
           "-t", "%.3f" % a.dur, "-r", str(FPS), "-an", "-vf", vf,
           *venc.args("mid"),
           "-movflags", "+faststart", str(dst)]
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError:
        dst.unlink(missing_ok=True)
        raise
    print("켄번스 클립:", dst, "(%s, %.1fs)" % (a.move, a.dur))


if __name__ == "__main__":
    main()
