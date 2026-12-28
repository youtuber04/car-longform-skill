# -*- coding: utf-8 -*-
"""브랜드 관문 (2026-12-20 사용자 지적 "BYD가 나와야 되는데 왜 토요타가 나와?").
주제 브랜드 소스(PREFIX, 기본 byd__)가 아닌 소스를 쓴 모든 장면의 앞·가운데·끝 프레임을 장면 번호와 함께 격자로 뽑는다.
→ _check/brand_NN.jpg 를 눈으로 보고 다른 브랜드 로고(토요타·벤츠·현대·기아·BMW·닷지 등)·박힌 글자가 보이면
   그 소스를 _search/ban.json 에 넣고 `TARGETS=.. PREFIX=byd__ python _match_reassign.py` 로 재배정, 다시 이 시트.
   다른 브랜드 0곳이 될 때까지 렌더 금지.
사용: PREFIX=byd__ python _brand_sheet.py
"""
import json, os, subprocess
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__)); os.chdir(OUT)
PREFIX = os.environ.get("PREFIX", "byd__")
p = json.load(open("_plan.json", encoding="utf-8"))
os.makedirs("_check", exist_ok=True)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 28)
except Exception:
    font = ImageFont.load_default()
rows = []
# SINCE=옛plan.json → 그 plan 과 소스·구간이 달라진 장면만 (재배정 뒤 바뀐 곳만 다시 검수)
OLD = json.load(open(os.environ["SINCE"], encoding="utf-8")) if os.environ.get("SINCE") else None
for k in sorted(p, key=int):
    c = p[k]["clip"]
    if OLD is not None and k in OLD and OLD[k].get("clip") == c:
        continue
    if OLD is None and c["src"].startswith(PREFIX):
        continue
    ims = []
    for f in (0.1, 0.5, 0.9):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(c["start"] + c["len"] * f), "-i", "source/%s.mp4" % c["src"],
                            "-frames:v", "1", "-vf", "scale=400:225", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        try:
            from io import BytesIO
            ims.append(Image.open(BytesIO(r.stdout)).convert("RGB"))
        except Exception:
            ims.append(Image.new("RGB", (400, 225)))
    row = Image.new("RGB", (1200, 225))
    for i, im in enumerate(ims):
        row.paste(im.resize((400, 225)), (i * 400, 0))
    d = ImageDraw.Draw(row); d.rectangle([0, 0, 420, 36], fill=(0, 0, 0))
    d.text((6, 2), "%s %s" % (k, c["src"][:28]), fill=(255, 255, 0), font=font)
    rows.append(row)
for n in range(0, len(rows), 8):
    part = rows[n:n + 8]; sheet = Image.new("RGB", (1200, 225 * len(part)))
    for i, r in enumerate(part):
        sheet.paste(r, (0, i * 225))
    sheet.save("_check/brand_%02d.jpg" % (n // 8), quality=85)
print("브랜드 확인 장면", len(rows), "· 시트", (len(rows) + 7) // 8, "장 → _check/brand_*.jpg")
