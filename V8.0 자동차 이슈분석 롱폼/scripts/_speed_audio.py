# -*- coding: utf-8 -*-
"""내레이션 배속 (사용자 확정 2026-12-23: 1.13배). 원본은 audio/_orig 에 보관하고 audio/NN.wav 를 배속본으로 바꾼다.
인터뷰·현장음(audio/nat_*.wav)은 건드리지 않는다. 다시 돌려도 _orig 기준이라 두 번 빨라지지 않는다.
python _speed_audio.py [OUT] [--speed 1.13]"""
import os, shutil, subprocess, sys
from pathlib import Path
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path.cwd()
SP = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 1.13
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
A = OUT / "audio"; O = A / "_orig"; O.mkdir(exist_ok=True)
n = 0
for f in sorted(A.glob("*.wav")):
    if f.name.startswith("nat_"):
        continue
    src = O / f.name
    if not src.is_file():
        shutil.copy2(f, src)
    tmp = f.with_suffix(".tmp.wav")
    subprocess.run([FF, "-v", "error", "-y", "-i", str(src), "-af", "atempo=%.3f" % SP, "-ar", "44100", "-ac", "1", str(tmp)], check=True)
    os.replace(tmp, f); n += 1
print("배속 %.2f배 적용 %d문장 (원본 audio/_orig)" % (SP, n))
