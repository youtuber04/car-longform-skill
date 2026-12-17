# -*- coding: utf-8 -*-
"""소스 창 검은 테두리 검사(사용자 지시 2026-11-08 — 소스 창에 검은 화면은 한 프레임도 안 됨).
완성본의 창(64,112 1360x765) 네 변 안쪽 띠 밝기를 0.5초마다 재서 20 미만이면 의심으로 출력. 0곳이어야 미리보기를 보낸다.
python black_check.py "OUT/final.mp4"
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
src = sys.argv[1]
r = subprocess.run([FF, "-v", "error", "-i", src, "-vf", "fps=2,crop=1360:765:64:112,scale=340:191,format=gray", "-f", "rawvideo", "-"],
                   capture_output=True).stdout
n = len(r) // (340 * 191); fr = np.frombuffer(r[: n * 340 * 191], np.uint8).reshape(n, 191, 340).astype(float)
bad = []
for i, f in enumerate(fr):
    L = f[30:160, 4:10].mean(); R = f[30:160, 330:336].mean(); T = f[4:10, 50:290].mean(); B = f[181:187, 50:290].mean()
    if min(L, R, T, B) < 20:
        bad.append((i / 2, round(L), round(R), round(T), round(B)))
print("프레임 %d · 검은 가장자리 의심 %d" % (n, len(bad)))
for b in bad[:40]:
    print("  %d:%04.1f  L%d R%d T%d B%d" % (b[0] // 60, b[0] % 60, *b[1:]))
sys.exit(1 if bad else 0)
