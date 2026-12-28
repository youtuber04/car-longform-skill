# -*- coding: utf-8 -*-
"""_plan.json 배정 화면(장면 가운데 프레임)과 대본을 나란히 — 대본-화면 일치 눈 검수용. _check/match_NN.jpg"""
import json, subprocess, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard/Pretendard-Bold.otf"), 15)
sc = json.load(open("scenes.json", encoding="utf-8"))["scenes"]; plan = json.load(open("_plan.json", encoding="utf-8"))
W, H = 300, 169
def one(s):
    c = plan[str(s["id"])]["clip"]; t = c["start"] + c["len"] / 2
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "source/%s.mp4" % c["src"], "-frames:v", "1", "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.frombytes("RGB", (W, H), r) if len(r) == W * H * 3 else Image.new("RGB", (W, H))
    cell = Image.new("RGB", (W, H + 44), "white"); cell.paste(im, (0, 44)); d = ImageDraw.Draw(cell)
    n = s["narration"]; d.text((3, 2), "%d %s" % (s["id"], n[:20]), font=F, fill="black"); d.text((3, 22), n[20:42], font=F, fill="black")
    return cell
with ThreadPoolExecutor(8) as ex: cells = list(ex.map(one, sc))
os.makedirs("_check", exist_ok=True)
for i in range(0, len(cells), 30):
    sh = Image.new("RGB", (W * 5, (H + 44) * 6), "white")
    for j, c in enumerate(cells[i:i + 30]): sh.paste(c, ((j % 5) * W, (j // 5) * (H + 44)))
    sh.save("_check/match_%s_%02d.jpg" % (os.environ.get("TAG", "v"), i // 30), quality=80)
print("시트", (len(cells) + 29) // 30)
