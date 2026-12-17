# -*- coding: utf-8 -*-
import subprocess, json, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import numpy as np
sys.path.insert(0, ".")
import movewin
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe"); FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
F = ImageFont.truetype(str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard/Pretendard-Bold.otf"), 16)
OLD = json.load(open("_search/src_info.json", encoding="utf-8")) if Path("_search/src_info.json").is_file() else {}
srcs = [p for p in sorted(Path("source").glob("*.mp4")) if p.stem not in OLD]
def strip(p):
    d = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout or 0)
    ims = []
    for k in range(6):
        t = d * (k + 0.5) / 6
        r = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", str(p), "-frames:v", "1", "-vf", "scale=256:144", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        ims.append(Image.frombytes("RGB", (256, 144), r) if len(r) == 256 * 144 * 3 else Image.new("RGB", (256, 144)))
    row = Image.new("RGB", (256 * 6, 166), "white")
    for k, im in enumerate(ims): row.paste(im, (k * 256, 22))
    ImageDraw.Draw(row).text((4, 2), "%s  (%.0fs)" % (p.stem, d), font=F, fill="black")
    prof = movewin.motion_profile(p)
    return p.stem, row, d, [round(float(x), 2) for x in prof]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(strip, srcs))
OLD.update({k: {"dur": d, "motion": m} for k, _, d, m in res}); json.dump(OLD, open("_search/src_info.json", "w", encoding="utf-8"))
for i in range(0, len(res), 14):
    sh = Image.new("RGB", (256 * 6, 166 * 14), "white")
    for j, (_, row, _, _) in enumerate(res[i:i + 14]): sh.paste(row, (0, j * 166))
    sh.save("_check/new_%02d.jpg" % (i // 14), quality=78)
print(len(res))
