# -*- coding: utf-8 -*-
"""실제 수집 댓글 → 뉴스풍 유튜브 댓글 카드로 footage/sNNN.mp4 덮어쓰기.
scenes_script.json 의 "comments"(sid→{author,likes,text,hi,subj}) 를 읽어,
각 댓글 장면의 기존 실사(블러·어둡게)를 배경으로, 흰 카드(아바타·핸들·공감수·형광펜 강조)를 올린다.
build render 뒤 · assemble 전에 돌린다(아직 _asm 캐시 없음).  실행: python _comment_cards.py OUT [--only 29,31]
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1]).resolve()
ONLY = None
if "--only" in sys.argv:
    ONLY = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
FDIR = Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/fonts_pretendard"
BOLD = str(FDIR / "Pretendard-Bold.otf")
EBOLD = str(FDIR / "Pretendard-ExtraBold.otf")
MED = str(FDIR / "Pretendard-Medium.otf")
SEMI = str(FDIR / "Pretendard-SemiBold.otf")
TMP = Path("E:/tmp_cmtcard"); TMP.mkdir(exist_ok=True)

PALETTE = [(0xE5, 0x4B, 0x4B), (0x3D, 0x7E, 0xDB), (0x2E, 0xA8, 0x6B), (0xB0, 0x5C, 0xD6),
           (0xE0, 0x8A, 0x2B), (0x18, 0xA3, 0xA8), (0xD1, 0x47, 0x8C), (0x5A, 0x63, 0xC7)]
W, H = 1920, 1080


def fdur(p):
    return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout or 0)


def wrap(draw, text, font, maxw):
    """글자 단위 그리디 줄바꿈 + 각 줄의 (문자 시작 index, 문자열)"""
    lines, cur, start = [], "", 0
    i = 0
    for ch in text:
        test = cur + ch
        if ch == "\n" or draw.textlength(test, font=font) > maxw:
            if ch == "\n":
                lines.append((start, cur)); cur = ""; start = i + 1
            else:
                lines.append((start, cur)); cur = ch; start = i
        else:
            cur = test
        i += 1
    if cur:
        lines.append((start, cur))
    return lines


def rrect(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def thumb(d, x, y, col):
    """작은 엄지척 아이콘"""
    d.rounded_rectangle([x, y + 14, x + 12, y + 34], radius=3, fill=col)        # 팔뚝
    d.rounded_rectangle([x + 14, y + 8, x + 40, y + 34], radius=5, fill=col)     # 손바닥
    d.rounded_rectangle([x + 20, y - 2, x + 30, y + 14], radius=4, fill=col)     # 엄지


def make_card(data, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    author, likes, text, hi = data["author"], str(data["likes"]), data["text"], data.get("hi", "")
    # ── 카드 박스
    cw, pad = 1360, 64
    f_hand = ImageFont.truetype(BOLD, 40)
    f_meta = ImageFont.truetype(MED, 30)
    f_body = ImageFont.truetype(SEMI, 48)
    f_like = ImageFont.truetype(SEMI, 34)
    bx = (W - cw) // 2
    # 본문 줄바꿈 먼저(높이 계산)
    tx0 = bx + pad + 112
    maxw = cw - (pad + 112) - pad
    lines = wrap(d, text, f_body, maxw)
    lh = 66
    body_h = len(lines) * lh
    card_h = 56 + 64 + body_h + 72 + 40   # 헤더+여백+본문+공감줄+아래여백
    by = (H - card_h) // 2 + 20
    # 그림자 + 카드
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([bx + 10, by + 16, bx + cw + 10, by + card_h + 16], radius=36, fill=(0, 0, 0, 120))
    img.alpha_composite(sh)
    rrect(d, [bx, by, bx + cw, by + card_h], 36, (255, 255, 255, 255))
    # ── 상단 뉴스 태그(카드 위)
    tag = "실시간 국민 반응"
    f_tag = ImageFont.truetype(EBOLD, 34)
    tw = d.textlength(tag, font=f_tag)
    tgx, tgy = bx, by - 74
    rrect(d, [tgx, tgy, tgx + tw + 104, tgy + 56], 28, (221, 24, 28, 255))
    d.ellipse([tgx + 30, tgy + 20, tgx + 46, tgy + 36], fill=(255, 255, 255, 255))
    d.text((tgx + 62, tgy + 9), tag, font=f_tag, fill=(255, 255, 255, 255))
    # ── 아바타
    col = PALETTE[int(hashlib.md5(author.encode()).hexdigest(), 16) % len(PALETTE)]
    ax, ay, ar = bx + pad, by + 60, 46
    d.ellipse([ax, ay, ax + ar * 2, ay + ar * 2], fill=col + (255,))
    ini = author[0].upper()
    f_ini = ImageFont.truetype(BOLD, 52)
    iw = d.textlength(ini, font=f_ini)
    d.text((ax + ar - iw / 2, ay + ar - 36), ini, font=f_ini, fill=(255, 255, 255, 255))
    # ── 핸들 + 메타
    hx, hy = ax + ar * 2 + 28, by + 60
    d.text((hx, hy), "@" + author, font=f_hand, fill=(15, 15, 15, 255))
    hwid = d.textlength("@" + author, font=f_hand)
    d.text((hx + hwid + 20, hy + 7), "· 공감 많은 댓글", font=f_meta, fill=(110, 110, 110, 255))
    # ── 형광펜(본문 밑) : hi 문자 구간을 줄마다 칠하기
    ty = by + 148
    if hi and hi in text:
        hs = text.index(hi); he = hs + len(hi)
        for li, (st, ls) in enumerate(lines):
            le = st + len(ls)
            a, b = max(hs, st), min(he, le)
            if a < b:
                pre = ls[:a - st]; seg = ls[a - st:b - st]
                x0 = tx0 + d.textlength(pre, font=f_body)
                x1 = x0 + d.textlength(seg, font=f_body)
                yy = ty + li * lh
                rrect(d, [x0 - 6, yy + 4, x1 + 6, yy + 56], 8, (255, 233, 74, 235))
    # ── 본문
    for li, (st, ls) in enumerate(lines):
        d.text((tx0, ty + li * lh), ls, font=f_body, fill=(17, 17, 17, 255))
    # ── 공감 줄
    ly = ty + body_h + 20
    thumb(d, tx0, ly, (90, 90, 90, 255))
    d.text((tx0 + 54, ly), likes, font=f_like, fill=(90, 90, 90, 255))
    lwid = d.textlength(likes, font=f_like)
    d.text((tx0 + 54 + lwid + 44, ly), "답글", font=f_like, fill=(130, 130, 130, 255))
    img.save(path)


def render(sid, data):
    src = OUT / "footage" / ("s%03d.mp4" % sid)
    if not src.is_file():
        print("  s%03d 없음(먼저 build render)" % sid); return
    dur = fdur(src)
    card = TMP / ("card_%03d.png" % sid)
    make_card(data, card)
    bg = OUT / "footage" / ("_bgsrc_%03d.mp4" % sid)
    src.replace(bg)   # 기존 실사를 배경 원본으로 옮김
    vf_bg = ("fps=30,scale=2240:1260:force_original_aspect_ratio=increase,boxblur=11:1,"
             "eq=brightness=-0.13:saturation=0.98:contrast=1.06,"
             "crop=1920:1080:x='(in_w-1920)/2+104*sin(t/1.5)':y='(in_h-1080)/2+56*cos(t/1.8)'[bg]")
    subprocess.run([FF, "-v", "error", "-y", "-i", str(bg), "-loop", "1", "-i", str(card),
                    "-filter_complex", "[0:v]" + vf_bg + ";[bg][1:v]overlay='6*sin(t/2.0)':'14*sin(t/1.7)':format=auto,format=yuv420p[v]",
                    "-map", "[v]", "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", str(src)], check=True)
    bg.unlink(missing_ok=True)
    print("  s%03d ✓ 댓글카드 (@%s · %s · %.1fs)" % (sid, data["author"], data["likes"], dur))


if __name__ == "__main__":
    comments = json.loads((OUT / "scenes_script.json").read_text(encoding="utf-8")).get("comments", {})
    ids = sorted(int(k) for k in comments)
    if ONLY:
        ids = [i for i in ids if i in ONLY]
    print("댓글 카드 %d개:" % len(ids), ids)
    for sid in ids:
        render(sid, comments[str(sid)])
    print("완료")
