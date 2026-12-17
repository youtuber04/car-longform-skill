# -*- coding: utf-8 -*-
"""썸네일: 테슬라(안방 역전) 배경 + 빨간 배너 + 거대 글자 + 하락 숫자 인셋"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import numpy as np
OUT = Path(__file__).resolve().parent
FD = Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/fonts_pretendard"
BLK = str(FD / "Pretendard-Black.otf"); BD = str(FD / "Pretendard-Bold.otf"); EB = str(FD / "Pretendard-ExtraBold.otf")
W, H = 1280, 720

bg = Image.open(OUT / "thumb/tesla.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
bg = ImageEnhance.Brightness(bg).enhance(1.02); bg = ImageEnhance.Contrast(bg).enhance(1.1); bg = ImageEnhance.Color(bg).enhance(1.14)
img = bg.convert("RGBA")
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(ov)
dd.rectangle([0, 0, W, 168], fill=(0, 0, 0, 95)); dd.rectangle([0, 452, W, H], fill=(8, 10, 28, 165))
img.alpha_composite(ov)


def layer(txt, size, fill, stroke=9, sfill=(0, 0, 0), font=BLK):
    f = ImageFont.truetype(font, size); l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10 - l, 10 - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im


def grad(txt, size, c1, c2, stroke=11):
    f = ImageFont.truetype(BLK, size); l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    w, h = r - l + 20, b - t + 20
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((10 - l, 10 - t), txt, font=f, fill=255)
    g = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        a = y / max(h - 1, 1); g[y, :, :3] = [int(c1[i] * (1 - a) + c2[i] * a) for i in range(3)]
    g[:, :, 3] = np.array(m)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(o).text((10 - l, 10 - t), txt, font=f, fill=(10, 20, 60), stroke_width=stroke, stroke_fill=(10, 20, 60))
    o.alpha_composite(Image.fromarray(g, "RGBA")); return o


def sh(lay):
    s = Image.new("RGBA", lay.size, (0, 0, 0, 0)); s.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .7))); return s


# 빨간 배너: 안방까지 뺏겼다
t1 = layer("현대차 ", 56, (255, 255, 255), 5); t2 = layer("안방까지 뺏겼다", 56, (255, 228, 40), 5)
bw = t1.width + t2.width + 56; bh = max(t1.height, t2.height) + 30
ban = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(ban)
bd.polygon([(16, 6), (bw, 0), (bw - 24, bh), (0, bh - 4)], fill=(210, 18, 28, 255))
ban.alpha_composite(t1, (28, 15)); ban.alpha_composite(t2, (28 + t1.width, 15))
ban = ban.rotate(5, expand=True, resample=Image.BICUBIC)
img.alpha_composite(sh(ban), (26, 28)); img.alpha_composite(ban, (18, 20))

# 거대 글자: 2027, 더 떨어진다
sm = layer("월 1만 대 팔리는 테슬라, 역전당했다", 34, (255, 255, 255), 5, font=BD)
img.alpha_composite(sh(sm), (48, 470)); img.alpha_composite(sm, (44, 466))
g1 = layer("2027, ", 108, (255, 255, 255), 10, (10, 20, 60))
g2 = grad("더 떨어진다", 108, (255, 150, 150), (230, 30, 40), 10)
y = 534
img.alpha_composite(sh(g1), (40, y + 7)); img.alpha_composite(g1, (32, y))
img.alpha_composite(sh(g2), (32 + g1.width + 7, y + 7)); img.alpha_composite(g2, (32 + g1.width, y))

# 하락 숫자 인셋(오른쪽 위)
cw, ch, cx, cy = 300, 150, W - 326, 192
card = Image.new("RGBA", (cw, ch), (255, 255, 255, 250)); cd = ImageDraw.Draw(card)
cd.text((24, 18), "현대차 국내", font=ImageFont.truetype(BD, 30), fill=(40, 40, 40))
dn = grad("▼ 15.6%", 58, (255, 110, 110), (210, 20, 30), 4)
card.alpha_composite(dn, (20, 56))
fr = Image.new("RGBA", (cw + 12, ch + 12), (210, 18, 28, 255)); fr.alpha_composite(card, (6, 6))
img.alpha_composite(sh(fr), (cx + 6, cy + 8)); img.alpha_composite(fr, (cx, cy))

assert 32 + g1.width + g2.width <= W, "글자 넘침"
img.convert("RGB").save(OUT / "thumbnail.jpg", quality=92)
print("thumbnail.jpg", 32 + g1.width + g2.width)
