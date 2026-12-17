# -*- coding: utf-8 -*-
"""눈으로 확인한 '문장 속 차 = 화면 속 차' 고정 배정(2026-10-31). 자동 배정보다 우선.
OUT/_fixes.json = {"장면번호": ["유튜브ID", 시작초], ...}  →  footage/sNNN.mp4 (1080p, 장면 길이+0.45초)
python fix_clips.py OUT [장면,장면,...]   — 끝나면 확인 시트 OUT/_verify/fixed.jpg (첫 프레임 포함, 1~2초 어긋남 확인)"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264
import json, subprocess, sys, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from toolpaths import ffmpeg as _ff; FF = _ff() or "ffmpeg"
except Exception:
    FF = "ffmpeg"
OUT = Path(sys.argv[1])
FX = json.loads((OUT / "_fixes.json").read_text(encoding="utf-8"))
SC = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
D = {int(s["id"]): float(s.get("dur_sec") or s.get("duration") or 5) for s in SC["scenes"]}
only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
tmp = OUT / "_fixdl"; tmp.mkdir(exist_ok=True)
FFDIR = str(Path(FF).parent) if Path(FF).is_file() else None
def job(k):
    v, a = FX[k]; d = D[int(k)] + 0.45; raw = tmp / ("raw%s.mp4" % k)
    for _ in range(3):
        raw.unlink(missing_ok=True)
        cmd = [sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "-f", "bv*[height<=1080][vcodec^=avc1]/bv*[height<=1080]",
               "--download-sections", "*%.2f-%.2f" % (max(0, a - 0.3), a + d + 0.6), "--force-keyframes-at-cuts",
               "--remux-video", "mp4", "-o", str(raw), "https://youtu.be/" + v]
        if FFDIR: cmd[5:5] = ["--ffmpeg-location", FFDIR]
        subprocess.run(cmd, capture_output=True)
        if raw.is_file(): break
    if not raw.is_file(): return k, "다운 실패"
    subprocess.run([FF, "-v", "error", "-y", "-ss", "%.2f" % (0.3 if a >= 0.3 else 0), "-i", str(raw), "-t", "%.3f" % d, "-an",
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,setsar=1",
                    *venc.args("mid"), str(OUT / "footage" / ("s%03d.mp4" % int(k)))])
    raw.unlink(missing_ok=True); return k, "ok"
ks = [k for k in FX if not only or k in only]
with ThreadPoolExecutor(5) as ex: res = list(ex.map(job, ks))
print("고정 배정", len(res), "실패", [x for x in res if x[1] != "ok"])
try:
    from PIL import Image, ImageDraw
    ids = sorted(int(k) for k in ks); W = 236
    sh = Image.new("RGB", (4 * (W + 4), len(ids) * 138), "white")
    for n, i in enumerate(ids):
        for j, t in enumerate((0.1, 1.5, 3.0, 4.3)):
            b = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", str(OUT / "footage" / ("s%03d.mp4" % i)), "-frames:v", "1",
                                "-vf", "scale=%d:133" % W, "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
            try: sh.paste(Image.open(io.BytesIO(b)), (j * (W + 4), n * 138))
            except Exception: pass
        ImageDraw.Draw(sh).text((4, n * 138 + 4), str(i), fill="yellow")
    sh.save(OUT / "_verify" / "fixed.jpg", quality=85); print("확인 시트", OUT / "_verify" / "fixed.jpg")
except Exception as e:
    print("시트 생략", e)
