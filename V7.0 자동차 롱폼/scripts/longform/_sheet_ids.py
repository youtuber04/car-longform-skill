# -*- coding: utf-8 -*-
"""python _sheet_ids.py 16,71,... out.jpg → 장면마다 영상 20/50/80% 프레임 3장 + 문장 (2열)"""
import json, subprocess, sys, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe"); FP = str(Path.home() / "ffmpeg/bin/ffprobe.exe")
ids = [int(x) for x in sys.argv[1].split(",")]
sc = {x["id"]: x for x in json.load(open("scenes.json", encoding="utf-8"))["scenes"]}
p = json.load(open("_plan.json", encoding="utf-8"))
font = ImageFont.truetype(str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard/Pretendard-Bold.otf"), 18)
def src(i):
    return sc[i]["media"]["src"]
TW, TH = 256, 144
rows = []
for i in ids:
    f = src(i)
    d = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 1)
    ims = []
    for r in (0.2, 0.5, 0.8):
        b = subprocess.run([FF, "-v", "error", "-ss", str(d * r), "-i", f, "-frames:v", "1", "-vf", "scale=%d:%d" % (TW, TH), "-f", "image2", "-c:v", "png", "-"], capture_output=True).stdout
        ims.append(Image.open(io.BytesIO(b)).convert("RGB") if b else Image.new("RGB", (TW, TH)))
    rows.append((i, (sc[i]["media"].get("from") or {}).get("src", sc[i]["media"]["src"]), sc[i]["narration"], ims))
cols = 2; cw = TW * 3 + 10; ch = TH + 46
sheet = Image.new("RGB", (cw * cols, ch * ((len(rows) + 1) // 2)), "white"); d = ImageDraw.Draw(sheet)
for k, (i, s, n, ims) in enumerate(rows):
    x, y = (k % cols) * cw, (k // cols) * ch
    for j, im in enumerate(ims):
        sheet.paste(im, (x + j * TW, y))
    d.text((x + 4, y + TH + 2), "%d %s" % (i, s[:40]), font=font, fill=(200, 0, 0))
    d.text((x + 4, y + TH + 22), n[:44], font=font, fill=(0, 0, 0))
sheet.save(sys.argv[2], quality=85)
print("시트", sys.argv[2], len(rows))
