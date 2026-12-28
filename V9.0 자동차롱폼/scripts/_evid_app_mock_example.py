# -*- coding: utf-8 -*-
"""보도로 확인된 BYD 공식 앱의 실제 한글 문구를 앱 화면 모양으로 재현 (방송사 그래픽은 쓰지 않음).
문구 근거: '서비스 (Seobiseu)', 서비스 신청 입력란 '들어 오세요이름', '들어 오세요이메일', '들어 오세요예약'.
출력: _evid/app_home.png, _evid/app_form.png + _evid/app_hl.json (강조 좌표)"""
import json
from PIL import Image, ImageDraw, ImageFont

F = "C:/Windows/Fonts/malgun.ttf"; FB = "C:/Windows/Fonts/malgunbd.ttf"
f = lambda s, b=False: ImageFont.truetype(FB if b else F, s)
W, H = 900, 1600
HL = {}


def phone(title):
    im = Image.new("RGB", (W, H), (244, 245, 247)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 90], fill=(255, 255, 255)); d.text((40, 28), "9:41", font=f(32, True), fill=(20, 20, 20))
    d.rectangle([0, 90, W, 200], fill=(255, 255, 255)); d.text((W // 2, 145), title, font=f(40, True), fill=(20, 20, 20), anchor="mm")
    return im, d


# 1) 홈 화면 아래 메뉴
im, d = phone("BYD")
d.rounded_rectangle([40, 240, W - 40, 900], 28, fill=(225, 228, 233))
d.text((W // 2, 560), "BYD", font=f(150, True), fill=(200, 30, 45), anchor="mm")
d.rectangle([0, H - 220, W, H], fill=(255, 255, 255))
tabs = ["홈", "차량", "서비스 (Seobiseu)", "나"]
xs = [110, 300, 560, 800]
for x, t in zip(xs, tabs):
    d.ellipse([x - 26, H - 190, x + 26, H - 138], outline=(60, 60, 60), width=4)
    d.text((x, H - 95), t, font=f(30, t.startswith("서비스")), fill=(20, 20, 20), anchor="mm")
bb = d.textbbox((560, H - 95), "서비스 (Seobiseu)", font=f(30, True), anchor="mm")
HL["app_home.png"] = [[bb[0] - 14, bb[1] - 10, bb[2] + 14, bb[3] + 10]]
im.save("_evid/app_home.png")

# 2) 서비스 신청 입력 화면
im, d = phone("서비스 신청")
rows = ["들어 오세요이름", "들어 오세요이메일", "들어 오세요예약"]
hl = []
for i, t in enumerate(rows):
    y = 280 + i * 190
    d.text((60, y), ["이름", "이메일", "예약 날짜"][i], font=f(32, True), fill=(40, 40, 40))
    d.rounded_rectangle([50, y + 55, W - 50, y + 150], 18, fill=(255, 255, 255), outline=(205, 208, 214), width=3)
    d.text((80, y + 102), t, font=f(36), fill=(150, 150, 155), anchor="lm")
    bb = d.textbbox((80, y + 102), "들어 오세요", font=f(36), anchor="lm")
    hl.append([bb[0] - 10, bb[1] - 12, bb[2] + 10, bb[3] + 12])
d.rounded_rectangle([50, H - 200, W - 50, H - 100], 24, fill=(200, 30, 45))
d.text((W // 2, H - 150), "제출", font=f(40, True), fill="white", anchor="mm")
HL["app_form.png"] = hl
im.save("_evid/app_form.png")
json.dump(HL, open("_evid/app_hl.json", "w"), indent=1)
print(HL)
