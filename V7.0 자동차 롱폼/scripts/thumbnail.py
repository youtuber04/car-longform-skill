#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""채널(봤어왕) 스타일 썸네일 1장 → OUT/thumbnail.jpg (1280x720, 2MB 이하).

레이아웃(채널 기존 썸네일 분석):
  위 검은 띠  : 노란 굵은 고딕 2줄(검은 테두리) — 숫자·고유명사로 '무슨 일'인지 한 번에
  가운데 사진 : 영상 속 가장 강한 인물 클로즈업(얼굴이 크게, 눈이 보이게). 2장이면 좌우로 붙인다
  아래 검은 띠: 하늘색 큰따옴표 한 줄 — 결과·반응을 한마디로
  (선택) 빨간 배지: 사진 위 오른쪽 위 작은 알약(예 '넷플릭스 1위')
CTR 원칙: 글자는 위 2줄 각 14자 안팎·아래 12자 안팎, 숫자를 넣고, 사실만(영상에서 말한 내용).

CLI:
  python thumbnail.py <OUT_dir> --img footage/sj_close.mp4@9 --top1 "..." --top2 "..." --quote "..." [--badge "..."]
  --img 는 OUT 기준 이미지/영상 경로. 영상이면 @초 로 그 시점 프레임을 쓴다. 두 번 주면 좌우 분할.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolpaths  # noqa: E402

SKILL_DIR = Path(__file__).resolve().parent.parent
FONT = SKILL_DIR / "hyperframes" / "assets" / "fonts" / "BlackHanSans-Regular.ttf"
W, H = 1280, 720
TOP_H, BOT_H = 190, 118
YELLOW, CYAN, RED = (255, 236, 0), (40, 225, 255), (230, 30, 40)
# clean(화이트·블루) 레이아웃 색
SKYBLUE, NAVY, ARROW_BLUE = (90, 200, 255), (12, 72, 150), (20, 110, 240)


def load_img(out: Path, spec: str) -> Image.Image:
    path, _, t = spec.partition("@")
    p = out / path if not Path(path).is_absolute() else Path(path)
    if p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
        tmp = Path(tempfile.mkdtemp()) / "f.png"
        ff = toolpaths.ffmpeg() or "ffmpeg"
        subprocess.run([ff, "-y", "-v", "error", "-ss", t or "1", "-i", str(p), "-frames:v", "1", str(tmp)], check=True)
        p = tmp
    return Image.open(p).convert("RGB")


def cover(img: Image.Image, w: int, h: int, focus_x: float = 0.5) -> Image.Image:
    s = max(w / img.width, h / img.height)
    im = img.resize((int(img.width * s + 0.5), int(img.height * s + 0.5)), Image.LANCZOS)
    x = int((im.width - w) * focus_x)
    y = int((im.height - h) * 0.35)  # 얼굴이 위쪽에 오도록 조금 위를 남긴다
    return im.crop((x, y, x + w, y + h))


def fit_font(draw, text, max_w, size):
    while size > 20:
        f = ImageFont.truetype(str(FONT), size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(str(FONT), size)


def stroke_text(draw, xy, text, font, fill, stroke=8, anchor="mm"):
    draw.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor=anchor)


def build(out: Path, imgs, top1, top2, quote, badge=None, focus=None, dst: Path | None = None) -> Path:
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    mid_h = H - TOP_H - BOT_H
    if len(imgs) == 1:
        canvas.paste(cover(imgs[0], W, mid_h, focus[0] if focus else 0.5), (0, TOP_H))
    else:
        half = W // 2
        canvas.paste(cover(imgs[0], half, mid_h, focus[0] if focus else 0.5), (0, TOP_H))
        canvas.paste(cover(imgs[1], W - half, mid_h, focus[1] if focus and len(focus) > 1 else 0.5), (half, TOP_H))
    # 사진 위아래 경계를 살짝 어둡게(띠와 자연스럽게)
    shade = Image.new("L", (W, mid_h), 0)
    sd = ImageDraw.Draw(shade)
    for i in range(40):
        a = int(150 * (1 - i / 40))
        sd.line([(0, i), (W, i)], fill=a)
        sd.line([(0, mid_h - 1 - i), (W, mid_h - 1 - i)], fill=a)
    canvas.paste(Image.new("RGB", (W, mid_h), (0, 0, 0)), (0, TOP_H), shade)
    # 사진 대비 살짝 올리기
    mid = canvas.crop((0, TOP_H, W, TOP_H + mid_h)).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    canvas.paste(mid, (0, TOP_H))

    d = ImageDraw.Draw(canvas)
    f1 = fit_font(d, top1, W - 60, 92)
    f2 = fit_font(d, top2, W - 60, 92)
    fs = min(f1.size, f2.size)
    f = ImageFont.truetype(str(FONT), fs)
    stroke_text(d, (W // 2, TOP_H * 0.30), top1, f, YELLOW)
    stroke_text(d, (W // 2, TOP_H * 0.76), top2, f, YELLOW)

    q = "“" + quote + "”"
    fq = fit_font(d, q, W - 80, 96)
    stroke_text(d, (W // 2, H - BOT_H // 2 + 4), q, fq, CYAN, stroke=6)

    if badge:
        fb = ImageFont.truetype(str(FONT), 44)
        tw = d.textlength(badge, font=fb)
        bx, by = W - tw - 70, TOP_H + 24
        d.rounded_rectangle([bx - 22, by - 8, bx + tw + 22, by + 58], radius=30, fill=RED, outline=(255, 255, 255), width=4)
        d.text((bx, by + 25), badge, font=fb, fill=(255, 255, 255), anchor="lm")

    dst = dst or (out / "thumbnail.jpg")
    dst.parent.mkdir(parents=True, exist_ok=True)
    q_ = 92
    while True:
        canvas.save(dst, "JPEG", quality=q_, optimize=True)
        if dst.stat().st_size < 1_900_000 or q_ < 60:
            break
        q_ -= 6
    return dst


def build_overlay(out: Path, img, top1, top2, quote, dst: Path, quote_marks=True) -> Path:
    """레퍼런스(2026-10-24 사용자 첨부 4장) 레이아웃: 사진이 위 82% 를 꽉 채우고 그 위에 노란 굵은 글자 1~2줄(두꺼운 검은 테두리),
    아래 검은 띠(18%)에 하늘색 굵은 글자 한 줄(큰따옴표 선택). 글자 크기는 폭에 맞춰 최대로."""
    BOT = 132
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    if isinstance(img, (list, tuple)) and len(img) > 1:   # 2장이면 좌우로 붙이고 경계를 부드럽게 섞는다
        L = cover(img[0], W // 2 + 80, H - BOT, 0.5); R = cover(img[1], W - W // 2 + 80, H - BOT, 0.5)
        canvas.paste(R, (W // 2 - 80, 0))
        m = Image.new("L", L.size, 255)
        md = ImageDraw.Draw(m)
        for i in range(160):
            md.line([(L.width - 160 + i, 0), (L.width - 160 + i, L.height)], fill=int(255 * (1 - i / 160)))
        canvas.paste(L, (0, 0), m)
    else:
        canvas.paste(cover(img[0] if isinstance(img, (list, tuple)) else img, W, H - BOT, 0.5), (0, 0))
    # 위쪽 글자 뒤만 살짝 어둡게(사진이 글자를 먹지 않게)
    sh = Image.new("L", (W, H - BOT), 0)
    sd = ImageDraw.Draw(sh)
    lines = [t for t in (top1, top2) if t]
    top_h = 120 * len(lines) + 40
    for i in range(top_h):
        sd.line([(0, i), (W, i)], fill=int(170 * (1 - i / top_h) ** 1.4))
    canvas.paste(Image.new("RGB", (W, H - BOT), (0, 0, 0)), (0, 0), sh)
    d = ImageDraw.Draw(canvas)
    fs = min(fit_font(d, t, W - 50, 118).size for t in lines)
    f = ImageFont.truetype(str(FONT), fs)
    for i, t in enumerate(lines):
        stroke_text(d, (W // 2, 14 + fs * 0.62 + i * (fs * 1.08)), t, f, YELLOW, stroke=11)
    q = ("“" + quote + "”") if quote_marks else quote
    fq = fit_font(d, q, W - 60, 104)
    stroke_text(d, (W // 2, H - BOT // 2 + 2), q, fq, CYAN, stroke=7)
    dst.parent.mkdir(parents=True, exist_ok=True)
    qv = 92
    while True:
        canvas.save(dst, "JPEG", quality=qv, optimize=True)
        if dst.stat().st_size < 1_900_000 or qv < 60:
            break
        qv -= 6
    return dst


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), size)


def fit_box(text, max_w, max_h, start=240):
    """폭·높이 모두 들어가는 최대 폰트."""
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    size = start
    while size > 28:
        f = _font(size)
        asc, desc = f.getmetrics()
        if tmp.textlength(text, font=f) <= max_w and (asc + desc) <= max_h:
            return f
        size -= 3
    return _font(size)


def fit_width(text, max_w, cap=180, lo=40):
    """폭에만 맞춰 최대 폰트(높이는 밴드를 글자에 맞추므로 제한 안 함)."""
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    size = cap
    while size > lo:
        f = _font(size)
        if tmp.textlength(text, font=f) <= max_w:
            return f
        size -= 3
    return _font(lo)


def draw_line_top(d, cx, top, text, font, face, edge, depth=6, dx=1.5, dy=1.6, stroke=8):
    """글자의 실제 윗면(glyph top)이 top 에 오도록 가로 가운데 정렬로 3D 글자를 그린다."""
    l, t, r, b = font.getbbox(text)
    x = cx - (r - l) / 2 - l
    y = top - t
    for i in range(depth, 0, -1):
        d.text((x + i * dx, y + i * dy), text, font=font, fill=edge, anchor="la")
    d.text((x, y), text, font=font, fill=face, stroke_width=stroke, stroke_fill=edge, anchor="la")
    return (r - l), (b - t)


def text_3d(d, xy, text, font, face, edge, depth=11, dx=1.6, dy=1.9, stroke=9, anchor="mm"):
    """입체(3D) 글자: 뒤로 edge 색을 겹겹이 깔아 두께를 만들고 위에 face 색 + edge 테두리."""
    x, y = xy
    for i in range(depth, 0, -1):
        d.text((x + i * dx, y + i * dy), text, font=font, fill=edge, anchor=anchor)
    d.text((x, y), text, font=font, fill=face, stroke_width=stroke, stroke_fill=edge, anchor=anchor)


def draw_card(canvas, card_text, arrow=True):
    """좌상단 흰색 가격/수치 카드(빨간 동그라미) + 파란 화살표. card_text = '라벨|큰숫자|보조숫자들'."""
    parts = [p.strip() for p in card_text.split("|")]
    label = parts[0] if parts else ""
    bignum = parts[1] if len(parts) > 1 else ""
    subs = parts[2] if len(parts) > 2 else ""
    cw, ch = 820, 300
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    box = [26, 26, cw - 26, int(ch * 0.60)]
    ld.rounded_rectangle(box, radius=24, fill=(250, 250, 250, 255))
    cy = (box[1] + box[3]) // 2
    fl = _font(56)
    ld.text((box[0] + 30, cy), label, font=fl, fill=(25, 25, 25, 255), anchor="lm")
    lab_w = ld.textlength(label, font=fl)
    fb = _font(78)
    nx = box[0] + 30 + lab_w + 44
    ld.text((nx, cy), bignum, font=fb, fill=(12, 12, 12, 255), anchor="lm")
    nw = ld.textlength(bignum, font=fb)
    ex0, ey0, ex1, ey1 = nx - 30, cy - 62, nx + nw + 30, cy + 62
    red = (222, 24, 34, 255)
    ld.ellipse([ex0, ey0, ex1, ey1], outline=red, width=9)              # 꽉 찬 굵은 빨간 타원
    ld.ellipse([ex0 - 5, ey0 - 3, ex1 + 4, ey1 + 4], outline=red, width=5)  # 손으로 그린 듯 겹선
    if subs:
        ld.text((nx - 8, box[3] + 10), subs, font=_font(42), fill=(120, 120, 120, 255), anchor="lm")
    rot = layer.rotate(4, expand=True, resample=Image.BICUBIC)
    canvas.paste(rot, (16, 8), rot)
    if arrow:
        ad = ImageDraw.Draw(canvas)
        tail, mid, tip = (300, 300), (470, 352), (590, 392)
        ad.line([tail, mid, (tip[0] - 46, tip[1] - 14)], fill=ARROW_BLUE, width=42, joint="curve")
        ad.polygon([tip, (tip[0] - 72, tip[1] - 60), (tip[0] - 58, tip[1] + 44)], fill=ARROW_BLUE)


def build_clean(out: Path, img, line1, line2, dst: Path, card=None, arrow=True, badge=None, focus=0.5) -> Path:
    """화이트·블루 clean 레이아웃(사용자 지시 2026-10-24, 신형 투싼 가격 레퍼런스):
    상단 = 제품/주제 실사 장면(파란 배경), 하단 = **완전 블랙 밴드** 위에 거대 2줄
    (1줄 흰색+검은 테두리, 2줄 하늘색+남색 3D 입체). 선택: 좌상단 흰 가격카드(빨간 동그라미)+파란 화살표."""
    im = img[0] if isinstance(img, (list, tuple)) else img
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    # 1) 자막 2줄 크기를 폭에 맞춰 먼저 확정하고, 검은 밴드를 그 '자막 높이'에 꼭 맞춘다(여백 최소).
    f1 = fit_width(line1, W - 72, cap=150)
    f2 = fit_width(line2, W - 56, cap=180)
    g1 = f1.getbbox(line1); gh1 = g1[3] - g1[1]
    g2 = f2.getbbox(line2); gh2 = g2[3] - g2[1]
    dep1, dep2, ddy = 5, 10, 1.6
    s1 = max(6, int(f1.size * 0.05))
    s2 = max(5, int(f2.size * 0.045))
    gap = int(gh2 * 0.06)
    pad_t = int(gh1 * 0.14) + s1
    pad_b = int(gh2 * 0.16) + s2 + int(dep2 * ddy)
    block = gh1 + gap + gh2
    band_top = max(int(H * 0.44), H - (pad_t + block + pad_b))
    # 2) 상단 실사 장면 + 경계 살짝 페더
    canvas.paste(cover(im, W, band_top + 44, focus), (0, 0))
    feh = 44
    fe = Image.new("L", (W, feh), 0)
    fed = ImageDraw.Draw(fe)
    for i in range(feh):
        fed.line([(0, i), (W, i)], fill=int(255 * (i / feh)))
    canvas.paste(Image.new("RGB", (W, feh), (0, 0, 0)), (0, band_top - feh), fe)
    ImageDraw.Draw(canvas).rectangle([0, band_top, W, H], fill=(0, 0, 0))
    d = ImageDraw.Draw(canvas)
    if card:
        draw_card(canvas, card, arrow)
        d = ImageDraw.Draw(canvas)
    # 3) 자막: 1줄 흰색(약한 3D), 2줄 하늘색 3D — glyph 윗면 기준으로 밴드에 딱 맞게 쌓는다.
    top1 = band_top + pad_t
    draw_line_top(d, W // 2, top1, line1, f1, (255, 255, 255), (0, 0, 0), depth=dep1, dy=ddy, stroke=s1)
    draw_line_top(d, W // 2, top1 + gh1 + gap, line2, f2, SKYBLUE, NAVY, depth=dep2, dy=ddy, stroke=s2)
    if badge:
        fbd = _font(44)
        tw = d.textlength(badge, font=fbd)
        bx, by = W - tw - 70, 24
        d.rounded_rectangle([bx - 22, by - 8, bx + tw + 22, by + 58], radius=30, fill=RED, outline=(255, 255, 255), width=4)
        d.text((bx, by + 25), badge, font=fbd, fill=(255, 255, 255), anchor="lm")
    dst.parent.mkdir(parents=True, exist_ok=True)
    qv = 92
    while True:
        canvas.save(dst, "JPEG", quality=qv, optimize=True)
        if dst.stat().st_size < 1_900_000 or qv < 60:
            break
        qv -= 6
    return dst


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--img", action="append", required=True, help="OUT 기준 경로, 영상이면 경로@초 (1~2번)")
    ap.add_argument("--focus", action="append", type=float, help="가로 위치 0~1(인물이 있는 쪽), --img 순서대로")
    ap.add_argument("--top1", required=True, help="clean 레이아웃에선 하단 1줄(흰색)")
    ap.add_argument("--top2", required=True, help="clean 레이아웃에선 하단 2줄(하늘색 3D)")
    ap.add_argument("--quote", default="", help="band/overlay 아래 한 줄(clean 에선 안 씀)")
    ap.add_argument("--badge", default=None)
    ap.add_argument("--layout", default="clean", choices=["clean", "band", "overlay"],
                    help="clean=화이트·블루 기본(상단 실사+하단 블랙밴드 2줄, 2026-10-24 투싼 레퍼런스) / "
                         "band=위·아래 검은 띠 / overlay=사진 위 노란 글자+아래 띠")
    ap.add_argument("--card", default=None, help="clean 좌상단 흰 카드: '라벨|큰숫자|보조숫자들' (예: 'H-Pick|31,400,000|28,945,450 2,861,345')")
    ap.add_argument("--no-arrow", action="store_true", help="clean 카드 옆 파란 화살표 생략")
    ap.add_argument("--no-quote-marks", action="store_true")
    ap.add_argument("--dst", default=None, help="저장 경로(기본 OUT/thumbnail.jpg). 썸네일 4종은 OUT/썸네일/썸네일_1.jpg ...")
    a = ap.parse_args()
    out = Path(a.out_dir)
    imgs = [load_img(out, s) for s in a.img[:2]]
    dstp = Path(a.dst) if a.dst else out / "thumbnail.jpg"
    if a.layout == "clean":
        focus = a.focus[0] if a.focus else 0.5
        dst = build_clean(out, imgs, a.top1, a.top2, dstp, card=a.card, arrow=not a.no_arrow, badge=a.badge, focus=focus)
        print("썸네일:", dst, "(%.0f KB)" % (dst.stat().st_size / 1024))
        return
    if a.layout == "overlay":
        dst = build_overlay(out, imgs, a.top1, a.top2, a.quote, Path(a.dst) if a.dst else out / "thumbnail.jpg",
                            not a.no_quote_marks)
        print("썸네일:", dst, "(%.0f KB)" % (dst.stat().st_size / 1024))
        return
    dst = build(out, imgs, a.top1, a.top2, a.quote, a.badge, a.focus, Path(a.dst) if a.dst else None)
    print("썸네일:", dst, "(%.0f KB)" % (dst.stat().st_size / 1024))


if __name__ == "__main__":
    _main()
