# -*- coding: utf-8 -*-
"""인터뷰 인용 화면 = 전화 인터뷰 카드 (2026-12-23 사용자 지정): 검은 배경 + 가운데 인물 사진 + 아래 음성 파형.
test_sound_breaks.py 가 만든 footage/nat_NN.mp4(방송 화면)를 같은 길이의 카드 영상으로 덮어쓴다(방송 화면 안 씀).
python _phone_cards.py OUT --photo photo/x.jpg --name "박용진" --title "규제합리화위원회 부위원장" [--credit "사진: … (CC BY 3.0)"] [--crop x0,y0,x1,y1]"""
import argparse, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--photo", required=True); ap.add_argument("--name", required=True)
ap.add_argument("--title", default=""); ap.add_argument("--credit", default=""); ap.add_argument("--crop", default="")
a = ap.parse_args(); OUT = Path(a.out).resolve()
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe"); FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
FD = Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/fonts_pretendard"
BLK, BD, MD = str(FD / "Pretendard-Black.otf"), str(FD / "Pretendard-Bold.otf"), str(FD / "Pretendard-Medium.otf")
W, H = 1920, 1080

# 배경 카드(정지 부분) — 사진은 원형, 이름·직함, '통화 중' 점, 출처
ph = Image.open(OUT / a.photo).convert("RGB")
if a.crop:
    x0, y0, x1, y1 = [float(v) for v in a.crop.split(",")]; pw, phh = ph.size
    ph = ph.crop((int(pw * x0), int(phh * y0), int(pw * x1), int(phh * y1)))
else:
    s = min(ph.size); ph = ph.crop(((ph.width - s) // 2, 0, (ph.width - s) // 2 + s, s))
D = 420; ph = ph.resize((D, D), Image.LANCZOS)
mask = Image.new("L", (D, D), 0); ImageDraw.Draw(mask).ellipse((0, 0, D, D), fill=255)
bg = Image.new("RGB", (W, H), (6, 7, 10)); dr = ImageDraw.Draw(bg)
cx, cy = W // 2, 330
glow = Image.new("L", (W, H), 0); ImageDraw.Draw(glow).ellipse((cx - D // 2 - 30, cy - D // 2 - 30, cx + D // 2 + 30, cy + D // 2 + 30), fill=90)
bg.paste((40, 120, 255), (0, 0), glow.filter(ImageFilter.GaussianBlur(40)))
dr = ImageDraw.Draw(bg); dr.ellipse((cx - D // 2 - 8, cy - D // 2 - 8, cx + D // 2 + 8, cy + D // 2 + 8), outline=(255, 255, 255), width=5)
bg.paste(ph, (cx - D // 2, cy - D // 2), mask)


def ctext(y, t, font, fill):
    l, tp, r, b = dr.textbbox((0, 0), t, font=font); dr.text((cx - (r - l) // 2, y), t, font=font, fill=fill)


ctext(cy + D // 2 + 36, a.name, ImageFont.truetype(BLK, 64), (255, 255, 255))
if a.title: ctext(cy + D // 2 + 116, a.title, ImageFont.truetype(BD, 34), (175, 185, 205))
f = ImageFont.truetype(BD, 30); t = "●  인터뷰 음성"; l, tp, r, b = dr.textbbox((0, 0), t, font=f)
dr.rounded_rectangle((cx - (r - l) // 2 - 22, 52, cx + (r - l) // 2 + 22, 104), radius=26, fill=(210, 30, 40)); dr.text((cx - (r - l) // 2, 58), t, font=f, fill=(255, 255, 255))
if a.credit: dr.text((cx + D // 2 + 18, cy + D // 2 - 30), a.credit, font=ImageFont.truetype(MD, 20), fill=(120, 128, 140))
base = OUT / "footage" / "_phone_base.png"; bg.save(base)

for v in sorted((OUT / "footage").glob("nat_*.mp4")):
    au = OUT / "audio" / (v.stem + ".wav")
    if not au.is_file(): continue
    dur = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout)
    tmp = v.with_suffix(".card.mp4")
    # 파형: 가운데 가로 1100×150, 흰-파랑, 오른쪽 아래 자막 자리 비움(y 800~950 은 자막과 겹치지 않게 760 위)
    fc = ("[1:a]apad,showwaves=s=1100x150:mode=cline:rate=30:colors=white:scale=sqrt:draw=full,format=rgba,colorchannelmixer=rr=0.55:gg=0.78:bb=1.0:aa=1.0[wv];"
          "[0:v][wv]overlay=(W-w)/2:%d:shortest=0[cmp];"
          "[cmp]scale=w='trunc(1920*min(1.10,1.02+0.006*t)/2)*2':h=-2:eval=frame,"
          "crop=1920:1080:x='(in_w-1920)/2+10*sin(t/1.3)':y='(in_h-1080)/2',format=yuv420p[v]" % (cy + D // 2 + 175))  # 파형 포함 전체 확대(최대 1.1배)+좌우 살짝 → 정지 판정 방지
    subprocess.run([FF, "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(base), "-i", str(au),
                    "-filter_complex", fc, "-map", "[v]", "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)], check=True)
    tmp.replace(v); print("카드", v.name, "%.1f초" % dur)
