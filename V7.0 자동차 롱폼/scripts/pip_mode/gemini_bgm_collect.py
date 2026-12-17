# -*- coding: utf-8 -*-
"""구글 제미나이(gemini.google.com 「음악」 모드)에서 받은 곡을 프로젝트로 모은다(사용자 지시 2026-11-08 — Suno 금지, 제미나이로).
제미나이 「트랙 다운로드 → 오디오만 / MP3 트랙」 은 ~/Downloads/<uuid>.tmp (내용은 mp3) 로 떨어진다.
python gemini_bgm_collect.py "OUT" --since "2026-11-08 12:00"   → 그 시각 뒤에 받은 오디오를 받은 순서대로 OUT/_bgm/bgm_1.mp3, bgm_2.mp3 …
python gemini_bgm_collect.py "OUT" --files a.tmp b.mp3           → 지정 파일을 순서대로
이미 있는 bgm_N 뒤에 이어 번호를 붙인다(--reset 이면 처음부터). 끝에 곡 수·총 길이 출력.
"""
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FP = str(Path.home() / "ffmpeg/bin/ffprobe.exe")
OUT = Path(sys.argv[1]).resolve(); dst = OUT / "_bgm"; dst.mkdir(exist_ok=True)


def dur(p):
    r = subprocess.run([FP, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name:format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True).stdout.split()
    try:
        return float(r[-1]) if r and len(r) >= 2 else 0.0
    except ValueError:
        return 0.0


if "--files" in sys.argv:
    src = [Path(x) for x in sys.argv[sys.argv.index("--files") + 1:] if not x.startswith("--")]
else:
    since = datetime.strptime(sys.argv[sys.argv.index("--since") + 1], "%Y-%m-%d %H:%M").timestamp() if "--since" in sys.argv else time.time() - 3 * 3600
    dl = Path.home() / "Downloads"
    src = sorted([p for p in dl.iterdir() if p.is_file() and p.suffix.lower() in (".tmp", ".mp3", ".m4a", ".wav") and p.stat().st_mtime >= since],
                 key=lambda p: p.stat().st_mtime)
if "--reset" in sys.argv:
    for old in dst.glob("bgm_*.mp3"):
        old.rename(old.with_suffix(".mp3.old"))
n = len(list(dst.glob("bgm_*.mp3")))
total = 0.0
for p in src:
    d = dur(p)
    if d < 30:   # 오디오가 아니거나 너무 짧음
        print("건너뜀", p.name, round(d, 1)); continue
    n += 1; out = dst / ("bgm_%d.mp3" % n); shutil.copy2(p, out); total += d
    print(out.name, "←", p.name, "%.0f초" % d)
all_d = sum(dur(p) for p in sorted(dst.glob("bgm_*.mp3")))
print("배경음악 %d곡 · 총 %.1f분" % (len(list(dst.glob("bgm_*.mp3"))), all_d / 60))
