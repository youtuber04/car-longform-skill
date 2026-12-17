# -*- coding: utf-8 -*-
"""시각이 찍힌 프레임 격자 — 문장 속 차가 원본 영상 몇 초에 나오는지 눈으로 찾는 도구(2026-10-31).
python time_grid.py OUT VIDEO_ID 시작초 끝초 간격초 태그  →  OUT/_verify/g_<태그>.jpg
원본은 OUT 아래 youtube_<ID>.mp4 (어느 하위 폴더든) 를 찾는다."""
import sys, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from toolpaths import ffmpeg as _ff; FF = _ff() or "ffmpeg"
except Exception:
    FF = "ffmpeg"
OUT = Path(sys.argv[1]); v = sys.argv[2]; a, b, st = map(float, sys.argv[3:6]); tag = sys.argv[6]
src = next((p for p in OUT.rglob("youtube_%s*.mp4" % v) if "_verify" not in p.parts), None)
if not src: sys.exit("원본 없음: youtube_%s.mp4" % v)
n = int((b - a) / st) + 1; cols = 8; rows = (n + cols - 1) // cols
dt = r"drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='%{pts\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black"
(OUT / "_verify").mkdir(exist_ok=True)
subprocess.run([FF, "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", str(src), "-vf",
                "fps=1/%g,scale=300:-2,setpts=PTS+%g/TB,%s,tile=%dx%d" % (st, a, dt, cols, rows), "-frames:v", "1",
                str(OUT / "_verify" / ("g_%s.jpg" % tag))])
print("격자", OUT / "_verify" / ("g_%s.jpg" % tag))
