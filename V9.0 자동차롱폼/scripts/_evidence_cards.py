# -*- coding: utf-8 -*-
"""증거 캡처 카드 (V9.0, 2026-12-20 사용자 지시 "대본에 맞는 자료를 너가 찾아가지고 캡처해서 넣어야지",
"BYD 코리아 공식 홈페이지 가서 확인하면 되잖아").
_evidence.json : {"장면id": {"img": "_evid/x.png", "crop": [x0,y0,x1,y1]|null, "hl": [[x0,y0,x1,y1],...], "blur": [[...]], "tag": "BYD코리아 공식 매뉴얼"}}
 - 좌표는 원본 이미지 기준. hl = 노란 형광펜(왼→오 그어짐), blur = 개인정보 모자이크(아이디·프로필).
 - 화면: 캡처 자체를 흐리게 깐 배경 + 그림자 카드 + 빨간 태그 + 천천히 형광펜 쪽으로 다가감(정지 0).
build render 뒤·조립 전에 실행 → footage/sNNN.mp4 덮어씀. 재렌더 땐 footage 를 지워야 원본 복구.
python _evidence_cards.py [프로젝트폴더]"""
import json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent).resolve()
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
SPEC = json.loads((OUT / "_evidence.json").read_text(encoding="utf-8"))
FB = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 34)
CW, CH, FPS = 1920, 1080, 30


def dur(sid):
    w = wave.open(str(OUT / ("audio/%02d.wav" % sid))); d = w.getnframes() / w.getframerate(); w.close(); return d


def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


for sid, s in SPEC.items():
    sid = int(sid); src = Image.open(OUT / s["img"]).convert("RGB")
    ox = oy = 0
    if s.get("crop"):
        ox, oy = s["crop"][0], s["crop"][1]; src = src.crop(tuple(s["crop"]))
    for r in s.get("blur", []):     # 개인정보 모자이크
        box = (r[0] - ox, r[1] - oy, r[2] - ox, r[3] - oy); reg = src.crop(box)
        src.paste(reg.resize((max(1, reg.width // 18), max(1, reg.height // 18))).resize(reg.size, Image.NEAREST), box[:2])
    # 카드 크기: 화면 안 1500x860 에 맞춤
    k = min(1500 / src.width, 800 / src.height, 2.4); cw, ch = int(src.width * k), int(src.height * k)
    card = src.resize((cw, ch), Image.LANCZOS)
    cx0, cy0 = (CW - cw) // 2, (CH - ch) // 2 + 45
    hls = [[(r[0] - ox) * k + cx0, (r[1] - oy) * k + cy0, (r[2] - ox) * k + cx0, (r[3] - oy) * k + cy0] for r in s.get("hl", [])]
    # 배경
    bg = src.resize((CW, int(CW * src.height / src.width)) if src.width / src.height > CW / CH else (int(CH * src.width / src.height), CH))
    bg = bg.crop(((bg.width - CW) // 2, (bg.height - CH) // 2, (bg.width - CW) // 2 + CW, (bg.height - CH) // 2 + CH)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.eval(bg, lambda v: int(v * 0.42))
    base = bg.copy()
    sh = Image.new("L", (CW, CH), 0); ImageDraw.Draw(sh).rounded_rectangle([cx0 + 10, cy0 + 16, cx0 + cw + 10, cy0 + ch + 16], 18, fill=170)
    base.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw, ch], 16, fill=255)
    base.paste(card, (cx0, cy0), m)
    if s.get("tag"):
        d = ImageDraw.Draw(base); tb = d.textbbox((0, 0), s["tag"], font=FB)
        d.rounded_rectangle([cx0, cy0 - 66, cx0 + tb[2] + 44, cy0 - 12], 10, fill=(214, 28, 40))
        d.text((cx0 + 22, cy0 - 39), s["tag"], font=FB, fill="white", anchor="lm")
    D = dur(sid); N = int(math.ceil(D * FPS)) + 2
    # 다가갈 중심 = 형광펜 영역 중심
    if hls:
        tx = (min(r[0] for r in hls) + max(r[2] for r in hls)) / 2; ty = (min(r[1] for r in hls) + max(r[3] for r in hls)) / 2
    else:
        tx, ty = CW / 2, CH / 2
    Z = 1.0 + min(0.32, 0.06 * D)
    dst = OUT / ("footage/s%03d.mp4" % sid)
    p = subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (CW, CH), "-r", str(FPS), "-i", "-",
                          "-t", "%.3f" % D, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(dst)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for i in range(N):
        t = i / FPS
        fr = base.copy()
        if hls:
            ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            for j, r in enumerate(hls):     # 하나씩 차례로 그어짐
                a = ease((t - 0.35 - j * 0.45) / 0.55)
                if a > 0:
                    od.rectangle([r[0], r[1], r[0] + (r[2] - r[0]) * a, r[3]], fill=(255, 226, 0, 105))
                    od.line([r[0], r[3] + 2, r[0] + (r[2] - r[0]) * a, r[3] + 2], fill=(255, 196, 0, 255), width=5)
            fr = Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")
        z = 1.0 + (Z - 1.0) * ease(t / max(D, 0.1)) + 0.004 * math.sin(t * 1.3)
        fx = CW / 2 + (tx - CW / 2) * ease(t / max(D, 0.1)) * 0.85; fy = CH / 2 + (ty - CH / 2) * ease(t / max(D, 0.1)) * 0.85
        w, h = CW / z, CH / z
        x0 = min(max(fx - w / 2, 0), CW - w); y0 = min(max(fy - h / 2, 0), CH - h)
        fr = fr.resize((CW, CH), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))
        try:
            p.stdin.write(np.asarray(fr, dtype=np.uint8).tobytes())
        except OSError:     # -t 길이를 다 채우면 ffmpeg 가 먼저 끝난다(정상)
            break
    try:
        p.stdin.close()
    except OSError:
        pass
    p.wait()
    print("증거 카드", sid, s["img"], "%.1f초" % D, flush=True)
