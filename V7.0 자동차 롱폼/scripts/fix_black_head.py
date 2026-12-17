# -*- coding: utf-8 -*-
"""모션 렌더 첫머리 검은 프레임 제거 (2026-10-27 테슬라 영상 7:55 — 장면 사이에 검은 화면이 번쩍).
hyperframes 가 첫 몇 프레임을 페이지가 그려지기 전(검정)으로 찍는 경우가 있다.
media/*_motion.mp4 마다 앞쪽 어두운 프레임(평균 밝기 < TH) 수를 세어 그만큼 잘라 내고,
같은 길이만큼 마지막 프레임을 늘려(tpad clone) 장면 길이·싱크는 그대로 둔다.
  python fix_black_head.py <OUT>      # assemble 전에 실행. 원본은 media/_blackhead_orig/ 에 보관
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264
import os
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
TH = 40          # 0~255 평균 밝기
SCAN = 30        # 앞쪽 최대 30프레임까지 검사
KEEP = OUT / "media" / "_blackhead_orig"


def lumas(p):
    raw = subprocess.run([FF, "-v", "error", "-i", str(p), "-frames:v", str(SCAN), "-vf", "scale=32:18,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    n = 32 * 18
    return [sum(raw[i:i + n]) / n for i in range(0, len(raw) - n + 1, n)]


fixed = []
for p in sorted((OUT / "media").glob("*_motion.mp4")):
    ys = lumas(p)
    k = 0
    while k < len(ys) and ys[k] < TH:
        k += 1
    if k == 0 or k >= len(ys):
        continue
    t = k / 30.0
    KEEP.mkdir(exist_ok=True)
    orig = KEEP / p.name
    # 2026-10-31 버그 수정: 첫머리가 어두운 파일 = 막 다시 렌더한 새 파일(잘라낸 파일은 어둡지 않다).
    # 예전엔 옛 백업이 있으면 그걸 잘라 써서, 다시 렌더한 장면이 옛 렌더로 되돌아갔다 → 항상 새 파일로 백업을 갱신.
    shutil.copy2(p, orig)
    tmp = p.with_suffix(".tmp.mp4")
    subprocess.run([FF, "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(orig),
                    "-vf", "tpad=stop_mode=clone:stop_duration=%.3f" % t, "-an",
                    *venc.args("cut"), "-r", "30", str(tmp)], check=True)
    os.replace(tmp, p)
    fixed.append("%s(%d)" % (p.name.split("_")[0], k))
print("검은 첫머리 제거 %d개: %s" % (len(fixed), " ".join(fixed)))
