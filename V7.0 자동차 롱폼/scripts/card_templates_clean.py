# -*- coding: utf-8 -*-
"""모션그래픽 카드 템플릿 'clean' — 깔끔한 화이트 + 파랑 고급 스타일 (HyperFrames 루트 html 생성).

사용자 지시(2026-10-23): "톤앤매너는 깔끔한 화이트 배경에 파랑색으로 글자 표기, 모션그래픽 고급스럽고 화려하게,
필요하면 3D 모션그래픽·타이포그래픽, 전체 화면이 필요하면 판단해서". scenes.json 최상위 "theme": "clean" 이면
motion_scenes.py 가 card_templates(v2 노랑) 대신 이 모듈을 쓴다. v2 는 그대로 둔다(다른 영상·세션용).

레이아웃 두 가지(씬별 media.layout, 없으면 builder 가 정함):
  panel — 실사 전체화면 + 카드 쪽만 흰 안개(베일) + 흰 유리 카드. 실사가 잘 보인다.
  full  — 흰 종이 배경(점 격자·푸른 빛 번짐) 위에 큰 타이포, 실사는 반대편 둥근 창(3D 기울기·천천히 밀려옴).
          실사가 화면 일부만 차지해 원본 영상 노출이 줄어든다(저작권 부담 완화).
종류: counter·compare·list·quote·headline·kinetic(v2 와 같은 vars) + chapter(섹션 표지: 큰 번호 + 제목).

모션 원칙(motion-effects 스킬·Cinetic): 한 물체가 모양을 바꾸며 움직인다(페이드로 바꿔치기 X), 등장은 한 박자씩 엇갈려,
글자는 expo.out 으로 안착(튀지 않음), 오버슈트는 진짜 착지(숫자·강조)에만 back.out(1.4), 정지 구간에도 작은 움직임 유지.
효과음(audio_fx.py) 시각은 v2 와 같다: counter tick 0.12 / compare pop 0.52 / list i=0.16+gap*i / quote type 0.16 /
headline marker 0.12+0.07*n / kinetic word i=0.02+step*i. chapter 는 섹션 첫 씬이라 riser 가 붙는다.
CSS filter·display/visibility 애니메이션 금지(HyperFrames 규칙). 글자 넘침은 FIT_JS 가 렌더 시점에 막는다.
"""

from __future__ import annotations

import html
import json
import math
import shutil
from pathlib import Path

import card_templates as V2   # FIT_JS·_count_rows 재사용

CARD_KINDS = ("counter", "compare", "list", "quote", "headline", "kinetic", "chapter")
FPS = 30
FONT_DIR = Path(__file__).resolve().parent.parent / "hyperframes" / "assets" / "fonts"
FONTS = ["Pretendard-Black.otf", "Pretendard-ExtraBold.otf", "Pretendard-Bold.otf", "Pretendard-SemiBold.otf"]

BLUE, NAVY, SKY = "#1F6BFF", "#0A2A6B", "#5AA9FF"


def ensure_fonts(proj: Path) -> bool:
    ok = True
    for f in FONTS:
        dst = proj / "assets" / "fonts" / f
        if not dst.is_file():
            src = FONT_DIR / f
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            else:
                ok = False
    return ok


def _e(s) -> str:
    return html.escape(str(s), quote=True)


CHECK = ('<svg class="chk" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#1F6BFF"/>'
         '<path id="%s" d="M11 21 L17.5 27 L29 14" fill="none" stroke="#fff" stroke-width="4.5" '
         'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="40" stroke-dashoffset="40"/></svg>')

HEAD = """<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      @font-face { font-family: "Pre"; font-weight: 900; src: url("assets/fonts/Pretendard-Black.otf"); }
      @font-face { font-family: "Pre"; font-weight: 800; src: url("assets/fonts/Pretendard-ExtraBold.otf"); }
      @font-face { font-family: "Pre"; font-weight: 700; src: url("assets/fonts/Pretendard-Bold.otf"); }
      @font-face { font-family: "Pre"; font-weight: 600; src: url("assets/fonts/Pretendard-SemiBold.otf"); }
      :root { --b: #1F6BFF; --b2: #0B49D6; --navy: #0A2A6B; --sky: #5AA9FF; --ink: #0E1B3A; --muted: #5B6B8C;
        --paper: #F7F9FD; --line: rgba(31,107,255,.16); }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1920px; height: 1080px; overflow: hidden; background: %(page_bg)s; }
      #root { position: relative; width: 100%%; height: 100%%; font-family: "Pre", sans-serif; color: var(--ink);
        letter-spacing: -0.02em; }
      /* 흰 종이 배경(full): 점 격자 + 푸른 빛 번짐 + 가는 선 */
      .paper { position: absolute; inset: 0; z-index: 0; background: var(--paper); }
      .paper .dots { position: absolute; inset: -40px; opacity: .55;
        background-image: radial-gradient(rgba(31,107,255,.16) 1.6px, transparent 1.7px); background-size: 34px 34px; }
      .paper .glow { position: absolute; width: 1300px; height: 1300px; border-radius: 50%%;
        background: radial-gradient(circle, rgba(90,169,255,.30) 0%%, rgba(90,169,255,0) 62%%); }
      .paper .rule { position: absolute; height: 2px; background: linear-gradient(90deg, rgba(31,107,255,0), rgba(31,107,255,.55), rgba(31,107,255,0)); }
      .veil { position: absolute; inset: 0; z-index: 1; }
      .zone { position: absolute; left: 110px; right: 110px; top: 90px; height: 690px; z-index: 5;
        display: flex; align-items: center; perspective: 1600px; }
      .wrap { position: relative; min-width: 0; max-width: 100%%; }
      /* 흰 유리 카드 */
      .card { position: relative; padding: 44px 54px 48px; border-radius: 30px; max-width: 1060px; overflow: hidden;
        background: linear-gradient(165deg, rgba(255,255,255,.98) 0%%, rgba(244,248,255,.96) 100%%);
        border: 1.5px solid rgba(31,107,255,.18);
        box-shadow: 0 2px 0 rgba(255,255,255,.9) inset, 0 34px 90px rgba(10,42,107,.28), 0 6px 18px rgba(10,42,107,.10); }
      .card .bar { position: absolute; left: 0; top: 0; height: 7px; width: 100%%; transform-origin: left center;
        background: linear-gradient(90deg, #1F6BFF, #5AA9FF); }
      .shine { position: absolute; top: -20%%; bottom: -20%%; left: 0; width: 30%%; z-index: 9; pointer-events: none;
        background: linear-gradient(100deg, rgba(255,255,255,0) 0%%, rgba(200,225,255,.55) 50%%, rgba(255,255,255,0) 100%%);
        transform: translateX(-160%%) skewX(-12deg); }
      .kick { display: inline-flex; align-items: center; gap: 14px; max-width: 100%%; overflow: hidden; white-space: nowrap;
        font-weight: 800; font-size: 32px; color: var(--b); letter-spacing: .01em; }
      .kick i { flex: none; display: block; width: 42px; height: 5px; border-radius: 3px; background: var(--b); transform-origin: left center; }
      .sub { margin-top: 20px; font-weight: 700; font-size: 36px; color: var(--muted); white-space: nowrap; }
      /* 숫자: 파랑 그라데이션 글자 + 밑줄 */
      /* 글자 크기는 .numrow 에 두고 안쪽은 em — FIT_JS 가 .numrow 하나만 줄이면 숫자·앞뒤 글자가 같이 줄어든다
         (안쪽에 px 를 두면 .numrow 기본 16px 부터 줄이다가 숫자가 점처럼 작아졌다) */
      .numrow { position: relative; display: inline-flex; max-width: 100%%; overflow: visible; align-items: baseline; gap: .06em;
        margin-top: 18px; font-size: 176px; padding: 0 .04em; }
      .numrow .num { font-weight: 900; font-size: 1em; line-height: 1.02; letter-spacing: -0.04em; white-space: nowrap;
        font-variant-numeric: tabular-nums; color: var(--b); text-shadow: 0 .05em 0 rgba(11,73,214,.18); }
      /* (background-clip:text 그라데이션 글자는 3D 회전·overflow:hidden 카드 안에서 통째로 안 보였다 — 단색으로) */
      .numrow .pre, .numrow .suf { font-weight: 900; color: var(--navy); white-space: nowrap; }
      .numrow .pre { font-size: .44em; } .numrow .suf { font-size: .41em; }
      .uline { height: 8px; border-radius: 4px; margin-top: 6px; background: linear-gradient(90deg, #1F6BFF, #5AA9FF);
        transform-origin: left center; }
      .ring { position: absolute; left: 50%%; top: 50%%; width: 280px; height: 280px; margin: -140px 0 0 -140px;
        border-radius: 50%%; border: 3px solid rgba(31,107,255,.65); opacity: 0; z-index: 0; }
      .pt { position: absolute; left: 50%%; top: 50%%; width: 10px; height: 10px; margin: -5px 0 0 -5px; border-radius: 50%%;
        background: #5AA9FF; opacity: 0; z-index: 0; }
      /* 비교 */
      .pair { margin-top: 26px; display: flex; align-items: stretch; gap: 22px; width: 920px; }
      .opt { flex: 1 1 0; min-width: 0; padding: 24px 30px 28px; border-radius: 22px; text-align: left; overflow: hidden; }
      .opt.dim { background: #EEF2F9; border: 1.5px solid rgba(10,42,107,.10); color: var(--navy); }
      .opt.hot { background: linear-gradient(150deg, #2A78FF 0%%, #0B49D6 100%%); color: #fff;
        box-shadow: 0 22px 50px rgba(31,107,255,.40), inset 0 2px 0 rgba(255,255,255,.35); }
      .ol { font-weight: 700; font-size: 30px; opacity: .8; white-space: nowrap; }
      .ov { margin-top: 6px; font-weight: 900; line-height: 1.1; white-space: normal; word-break: keep-all; letter-spacing: -0.03em; }
      .chev { flex: none; align-self: center; display: flex; gap: 0; font-weight: 900; font-size: 60px; color: var(--b); }
      .chev span { opacity: .15; }
      .stamp { display: inline-flex; align-items: center; gap: 12px; margin-top: 26px; padding: 12px 26px 13px; border-radius: 999px;
        background: rgba(31,107,255,.10); color: var(--b2); font-weight: 800; font-size: 34px; white-space: nowrap; max-width: 100%%; overflow: hidden;
        border: 1.5px solid rgba(31,107,255,.35); }
      .stamp b { width: 12px; height: 12px; border-radius: 50%%; background: var(--b); flex: none; }
      /* 목록: 원근으로 겹쳐 있다 펼쳐지는 줄(perspective shift) */
      ul { list-style: none; margin-top: 18px; transform-style: preserve-3d; }
      li { display: flex; align-items: center; gap: 22px; margin-top: 14px; padding: 16px 22px 16px 16px; border-radius: 18px;
        background: #fff; border: 1.5px solid rgba(10,42,107,.09); box-shadow: 0 10px 26px rgba(10,42,107,.10); }
      li .n { flex: none; width: 58px; height: 58px; border-radius: 16px; color: #fff; font-weight: 900; font-size: 32px;
        display: flex; align-items: center; justify-content: center; background: linear-gradient(150deg, #2A78FF, #0B49D6); }
      li .it { flex: 1; min-width: 0; font-weight: 800; color: var(--navy); line-height: 1.22; white-space: normal; word-break: keep-all; }
      .chk { flex: none; width: 44px; height: 44px; }
      /* 인용 */
      .quote { position: relative; padding: 54px 60px 46px 76px; border-radius: 30px; max-width: 1040px; overflow: hidden;
        background: rgba(255,255,255,.97); border: 1.5px solid rgba(31,107,255,.18);
        box-shadow: 0 34px 90px rgba(10,42,107,.28); }
      .quote .rule { position: absolute; left: 36px; top: 46px; bottom: 46px; width: 6px; border-radius: 3px;
        background: linear-gradient(180deg, #1F6BFF, #5AA9FF); transform-origin: top center; }
      .qm { position: absolute; right: 40px; top: -6px; font-weight: 900; font-size: 210px; line-height: 1; color: rgba(31,107,255,.14); }
      .qt { position: relative; font-weight: 800; font-size: 62px; line-height: 1.32; color: var(--navy); word-break: keep-all; }
      .who { margin-top: 26px; display: flex; align-items: center; gap: 16px; white-space: nowrap; }
      .who .nm { padding: 8px 20px 9px; border-radius: 999px; background: var(--b); color: #fff; font-weight: 800; font-size: 30px; white-space: nowrap; }
      .who .role { font-weight: 600; font-size: 30px; color: var(--muted); white-space: nowrap; overflow: hidden; }
      /* 헤드라인·키네틱 */
      .hl, .kin { position: relative; font-weight: 900; line-height: 1.18; color: var(--navy); word-break: keep-all; letter-spacing: -0.035em; }
      .slab { position: relative; padding: 40px 54px 44px; border-radius: 30px; max-width: 1200px;
        background: rgba(255,255,255,.95); border: 1.5px solid rgba(31,107,255,.16); box-shadow: 0 34px 90px rgba(10,42,107,.26); }
      .hl { max-width: 1100px; }
      .kin { max-width: 1560px; text-align: center; }
      .ribbon { position: relative; padding: 34px 70px 40px; border-radius: 36px;
        background: rgba(255,255,255,.95); box-shadow: 0 34px 90px rgba(10,42,107,.26); border: 1.5px solid rgba(31,107,255,.16); }
      /* 마스크 타이포(motion-design 스킬): 단어가 자기 칸 아래에서 올라온다 */
      .w { display: inline-block; margin-right: .16em; position: relative; overflow: hidden; vertical-align: top;
        padding: .02em .04em .1em; }
      .wi { display: inline-block; position: relative; }
      .w.acc { color: #fff; padding: 0 .16em; isolation: isolate; }
      .mk { position: absolute; left: 0; right: 0; top: .04em; bottom: -.02em; border-radius: .14em; z-index: -1;
        background: linear-gradient(150deg, #2A78FF, #0B49D6); transform-origin: left center; box-shadow: 0 14px 34px rgba(31,107,255,.38); }
      /* full 레이아웃: 큰 타이포 */
      .ghost { position: absolute; font-weight: 900; color: transparent; -webkit-text-stroke: 2px rgba(31,107,255,.11);
        white-space: nowrap; letter-spacing: -0.05em; z-index: 0; }
      .bigidx { font-weight: 900; font-size: 300px; line-height: .9; letter-spacing: -0.06em; color: transparent;
        -webkit-text-stroke: 3px var(--b); }
      .ctitle { margin-top: 22px; font-weight: 900; font-size: 104px; line-height: 1.12; color: var(--navy); word-break: keep-all;
        max-width: 980px; letter-spacing: -0.04em; }
      .mline { overflow: hidden; }
      .prog { display: flex; gap: 10px; margin-top: 34px; }
      .prog b { width: 58px; height: 6px; border-radius: 3px; background: rgba(31,107,255,.18); }
      .prog b.on { background: var(--b); }
      .frame { position: absolute; z-index: 3; border-radius: 30px; border: 2px solid rgba(31,107,255,.35);
        box-shadow: 0 40px 100px rgba(10,42,107,.30); pointer-events: none; }
      .tag { position: absolute; z-index: 4; padding: 10px 20px 11px; border-radius: 999px; background: #fff; color: var(--b);
        font-weight: 800; font-size: 26px; box-shadow: 0 10px 26px rgba(10,42,107,.18); white-space: nowrap; }
      .tag b { display: inline-block; width: 10px; height: 10px; border-radius: 50%%; background: #FF3B30; margin-right: 10px; }
    </style>
  </head>
  <body>
"""

FIT_JS = V2.FIT_JS.replace(
    '[[".ov", 2], [".it", 2], [".qt", 4], [".hl", 3], [".kin", 2], [".ol", 1], [".chip", 1],\n'
    '                     [".stamp", 1], [".sub", 1], [".role", 1], [".tile", 1]]',
    '[[".ov", 2], [".it", 2], [".qt", 4], [".hl", 3], [".kin", 2], [".ol", 1], [".kick", 1],\n'
    '                     [".stamp", 1], [".sub", 1], [".role", 1], [".ctitle", 3], [".nm", 1]]')
assert FIT_JS != V2.FIT_JS, "FIT_JS RULES 치환 실패"


def _fit(text: str, steps) -> int:
    return V2._fit(text, steps)


def _fit_num(pre: str, num: str, suf: str, avail: float, start: int) -> int:
    """숫자 줄 글자 크기를 실제 Pretendard Black 폭으로 미리 계산한다.
    렌더(HyperFrames) 때는 .clip 요소가 측정 시점에 숨겨져 있어 FIT_JS 가 숫자 줄을 못 줄였다(2026-10-23, 카드·실사 창 밖으로 넘침)."""
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(str(FONT_DIR / "Pretendard-Black.otf"), 100)
        w = f.getlength(num) + 0.44 * f.getlength(pre) + 0.41 * f.getlength(suf)
        w = w / 100.0 + 0.06 * 2 + 0.08          # em 단위 폭(+ 간격·여백)
    except Exception:
        w = 0.62 * len(num) + 0.3 * len(pre) + 0.3 * len(suf) + 0.2
    return int(max(60, min(start, avail / w * 0.96)))


def _burst(prefix: str, n: int, tl, t: float, radius: int = 220):
    # 2026-10-24 motion-design 스킬(howseen) anti-AI 규칙: 파티클 금지 → 은은한 링 하나만 남긴다(n 은 무시)
    parts = ['<div class="ring" id="%sring"></div>' % prefix]
    tl.append(f'tl.fromTo("#{prefix}ring", {{opacity:.55, scale:.5}}, {{opacity:0, scale:2.0, duration:.9, ease:"expo.out"}}, {t:.2f});')
    for i in range(0):
        a = 2 * math.pi * i / n + 0.35
        r = radius * (0.75 + 0.35 * ((i * 37) % 10) / 10)
        dx, dy = round(math.cos(a) * r), round(math.sin(a) * r * 0.7)
        pid = "%sp%d" % (prefix, i)
        parts.append('<div class="pt" id="%s"></div>' % pid)
        tl.append(f'tl.fromTo("#{pid}", {{opacity:.9, x:0, y:0, scale:1}}, {{opacity:0, x:{dx}, y:{dy}, scale:.3, duration:.8, ease:"power3.out"}}, {t:.2f});')
    return "".join(parts)


def _video(src, start, D, style, vid="bgv"):
    return (f'      <video id="{vid}" class="clip" src="{_e(src)}" muted playsinline data-start="0" data-duration="{D}" '
            f'data-media-start="{round(start, 2)}" data-track-index="0" style="{style}"></video>\n')


def _veil(side: str, D: float) -> str:
    if side == "left":
        g = "linear-gradient(90deg, rgba(247,249,253,.88) 0%, rgba(247,249,253,.55) 38%, rgba(247,249,253,0) 66%)"
    elif side == "right":
        g = "linear-gradient(270deg, rgba(247,249,253,.88) 0%, rgba(247,249,253,.55) 38%, rgba(247,249,253,0) 66%)"
    else:
        g = "radial-gradient(ellipse 70% 52% at 50% 44%, rgba(247,249,253,.70) 0%, rgba(247,249,253,.25) 62%, rgba(247,249,253,0) 100%)"
    return (f'      <div class="veil clip" id="veil" data-start="0" data-duration="{D}" data-track-index="1" '
            f'style="background:{g}"></div>\n')


def _paper(D: float, side: str) -> str:
    gx = "62%" if side == "left" else "-20%"
    return (f'      <div class="paper clip" id="paper" data-start="0" data-duration="{D}" data-track-index="1">'
            f'<div class="dots" id="dots"></div><div class="glow" id="glow" style="left:{gx};top:-30%"></div>'
            f'<div class="rule" id="rl1" style="left:110px;width:700px;top:836px"></div></div>\n')


def _window(side: str):
    """full 레이아웃에서 실사 창 위치 — 내용 반대편. (x, y, w, h)"""
    w, h = 900, 560
    x = 1920 - 100 - w if side == "left" else 100
    return x, 160, w, h


def build(kind: str, v: dict, dur: float, bg_src: str | None = None, bg_start: float = 0.0,
          side: str = "left", transparent: bool = False, layout: str = "panel", chapter_index: int = 1,
          chapter_total: int = 6) -> str:
    if kind not in CARD_KINDS:
        raise ValueError("clean 템플릿에 없는 kind: %s" % kind)
    D = round(dur, 3)
    if kind == "kinetic" and layout == "panel":
        side = "center"
    if kind == "chapter":
        layout = "full"
        side = "left"
    full = layout == "full"
    if full and side == "center":
        side = "left"
    justify = {"left": "flex-start", "right": "flex-end"}.get(side, "center")
    scale = 1.08 if (kind == "list" and len(v.get("items") or []) >= 4) else 1.16
    if full:
        scale = 1.0
    origin = {"left": "left center", "right": "right center"}.get(side, "center center")
    parts = [HEAD % {"page_bg": "transparent" if transparent else "#F7F9FD"},
             f'    <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" '
             f'data-width="1920" data-height="1080">\n']
    tl = []

    # ---- 배경: panel = 실사 전체화면 + 베일 / full = 흰 종이 + 실사 창(3D)
    if full:
        parts.append(_paper(D, side))
        tl.append('tl.fromTo("#dots", {x:0, y:0}, {x:-34, y:-20, duration:%.2f, ease:"none"}, 0);' % D)
        tl.append('tl.fromTo("#glow", {scale:.9, opacity:.6}, {scale:1.08, opacity:1, duration:%.2f, ease:"sine.inOut"}, 0);' % D)
        tl.append('tl.fromTo("#rl1", {scaleX:0, transformOrigin:"left center"}, {scaleX:1, duration:.9, ease:"expo.out"}, .2);')
        if bg_src and not transparent:
            x, y, w, h = _window(side)
            ry = -14 if side == "left" else 14
            parts.append(_video(bg_src, bg_start, D,
                                f"position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;object-fit:cover;z-index:2;"
                                f"border-radius:30px;clip-path:inset(0 round 30px);transform-origin:center"))
            parts.append(f'      <div class="frame clip" id="frm" data-start="0" data-duration="{D}" data-track-index="3" '
                         f'style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>\n')
            tl.append(f'tl.fromTo("#bgv", {{opacity:0, rotationY:{ry * 2}, rotationX:6, scale:.86, transformPerspective:1800}}, '
                      f'{{opacity:1, rotationY:{ry}, rotationX:2, scale:1, duration:.8, ease:"expo.out"}}, 0);')
            tl.append(f'tl.to("#bgv", {{rotationY:{ry * 0.5:.1f}, scale:1.035, duration:{max(0.5, D - 0.8):.2f}, ease:"sine.inOut"}}, .8);')
            tl.append(f'tl.fromTo("#frm", {{opacity:0, rotationY:{ry * 2}, rotationX:6, scale:.86, transformPerspective:1800}}, '
                      f'{{opacity:1, rotationY:{ry}, rotationX:2, scale:1, duration:.8, ease:"expo.out"}}, 0);')
            tl.append(f'tl.to("#frm", {{rotationY:{ry * 0.5:.1f}, scale:1.035, duration:{max(0.5, D - 0.8):.2f}, ease:"sine.inOut"}}, .8);')
    else:
        if bg_src and not transparent:
            parts.append(_video(bg_src, bg_start, D, "position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;z-index:0;transform-origin:50% 45%"))
            tl.append('tl.fromTo("#bgv", {scale:1.0}, {scale:1.05, duration:%.2f, ease:"sine.inOut"}, 0);' % D)
        parts.append(_veil(side, D))

    parts.append(f'      <div class="zone clip" id="zone" data-start="0" data-duration="{D}" data-track-index="5" '
                 f'style="justify-content:{justify}{";right:" + str(100 + 900 + 60) + "px" if (full and side == "left") else ""}'
                 f'{";left:" + str(100 + 900 + 60) + "px" if (full and side == "right") else ""}">\n'
                 f'        <div class="wrap" id="wrap" style="transform:scale({scale});transform-origin:{origin}">\n')

    tl.append('tl.fromTo("#zone", {scale:1.0}, {scale:1.02, duration:%.2f, ease:"sine.inOut"}, 0);' % D)

    def card_in(sel="#card"):
        # 3D 기울기는 은은하게(±10도) — 과한 3D 뒤집기는 'AI 모션' 티가 난다(motion-design 스킬)
        ry = -10 if side == "left" else (10 if side == "right" else 0)
        tl.append(f'tl.fromTo("{sel}", {{opacity:0, rotationY:{ry}, rotationX:4, y:34, scale:.9, transformPerspective:1600}}, '
                  f'{{opacity:1, rotationY:0, rotationX:0, y:0, scale:1, duration:.55, ease:"expo.out"}}, 0);')
        tl.append('tl.fromTo("#bar", {scaleX:0}, {scaleX:1, duration:.6, ease:"expo.out"}, .12);')
        tl.append('tl.fromTo("#shine", {xPercent:-160}, {xPercent:420, duration:.9, ease:"power2.inOut"}, .35);')
        # 정지 구간에도 살아 있게: 아주 느린 떠오름
        tl.append(f'tl.to("{sel}", {{y:-8, duration:{max(0.5, D - 0.6):.2f}, ease:"sine.inOut"}}, .6);')

    def kick(text, tid="lab"):
        return f'            <div class="kick" id="{tid}"><i id="{tid}i"></i>{_e(text)}</div>\n'

    def kick_in(tid="lab", t=0.08):
        tl.append(f'tl.fromTo("#{tid}i", {{scaleX:0}}, {{scaleX:1, duration:.35, ease:"expo.out"}}, {t:.2f});')
        tl.append(f'tl.fromTo("#{tid}", {{opacity:0, x:-16}}, {{opacity:1, x:0, duration:.35, ease:"expo.out"}}, {t + 0.05:.2f});')

    if kind == "counter":
        end = float(v["end"]); start = float(v.get("start", 0)); dec = int(v.get("decimals", 0))
        COUNT = round(min(1.1, max(0.6, D * 0.3)), 2)
        frames = max(2, int(COUNT * FPS))
        rows = V2._count_rows(start, end, dec, frames)
        land = 0.12 + COUNT
        box = not full
        if box:
            parts.append('          <div class="card" id="card"><div class="bar" id="bar"></div><div class="shine" id="shine"></div>\n')
        else:
            parts.append('          <div id="card">\n')
        if v.get("label"):
            parts.append(kick(v["label"]))
        # 카드 안 폭: panel = 카드 최대 1060 - 좌우 여백 108, full = 글자 구역(실사 창 옆) 750
        size = "font-size:%dpx" % _fit_num(v.get("prefix", ""), rows[-1], v.get("suffix", ""),
                                           750 if full else 952, 230 if full else 176)
        parts.append(f'            <div class="numrow" id="nr" style="{size}">' + _burst("b", 12, tl, land) +
                     f'<span class="pre">{_e(v.get("prefix", ""))}</span><span class="num" id="val">{_e(rows[-1])}</span>'
                     f'<span class="suf">{_e(v.get("suffix", ""))}</span></div>\n')
        parts.append('            <div class="uline" id="ul"></div>\n')
        if v.get("sub"):
            parts.append(f'            <div class="sub" id="sub">{_e(v["sub"])}</div>\n')
        parts.append('          </div>\n')
        if box:
            card_in()
        else:
            tl.append('tl.fromTo("#card", {opacity:0, x:-40}, {opacity:1, x:0, duration:.5, ease:"expo.out"}, 0);')
        if v.get("label"):
            kick_in()
        # 3D 회전(rotationX)은 overflow:hidden 카드 안에서 헤드리스 렌더 때 숫자가 통째로 사라졌다 → 2D 로
        tl.append('tl.fromTo("#nr", {opacity:0, y:50, scaleY:.55, transformOrigin:"50% 100%"}, '
                  '{opacity:1, y:0, scaleY:1, duration:.5, ease:"expo.out"}, .1);')
        # 처음 html 에는 '최종 숫자'를 넣어 FIT_JS 가 가장 긴 값으로 크기를 맞추게 하고, 0초에 시작 숫자로 돌린다
        # (0 으로 맞추면 세는 동안 숫자가 길어져 카드·실사 창 밖으로 넘쳤다)
        tl.append('tl.set("#val", {textContent:%s}, 0);' % json.dumps(rows[0], ensure_ascii=False))
        for i, r in enumerate(rows):
            tl.append('tl.set("#val", {textContent:%s}, %.3f);' % (json.dumps(r, ensure_ascii=False), 0.12 + COUNT * i / frames))
        tl.append(f'tl.fromTo("#ul", {{scaleX:0}}, {{scaleX:1, duration:.45, ease:"expo.out"}}, {land - 0.05:.2f});')
        tl.append(f'tl.to("#nr", {{scale:1.06, duration:.12, ease:"power2.out"}}, {land:.2f});')
        tl.append(f'tl.to("#nr", {{scale:1, duration:.34, ease:"back.out(1.4)"}}, {land + 0.12:.2f});')
        if v.get("sub"):
            tl.append(f'tl.fromTo("#sub", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.32, ease:"expo.out"}}, {min(0.6, land):.2f});')

    elif kind == "compare":
        lv, rv = str(v.get("left_value", "")), str(v.get("right_value", ""))
        size = min(_fit(lv, [(4, 96), (6, 80), (8, 64), (99, 52)]), _fit(rv, [(4, 96), (6, 80), (8, 64), (99, 52)]))
        nw = lambda t: ";white-space:nowrap" if len(t.replace(" ", "")) <= 6 else ""
        parts.append('          <div class="card" id="card"><div class="bar" id="bar"></div><div class="shine" id="shine"></div>\n')
        if v.get("title"):
            parts.append(kick(v["title"]))
        parts.append('            <div class="pair">\n'
                     f'              <div class="opt dim" id="o1"><div class="ol">{_e(v.get("left_label", ""))}</div>'
                     f'<div class="ov" style="font-size:{size}px{nw(lv)}">{_e(lv)}</div></div>\n'
                     '              <div class="chev" id="chev"><span id="c0">&#8250;</span><span id="c1">&#8250;</span><span id="c2">&#8250;</span></div>\n'
                     f'              <div class="opt hot" id="o2"><div class="ol">{_e(v.get("right_label", ""))}</div>'
                     f'<div class="ov" style="font-size:{size}px{nw(rv)}">{_e(rv)}</div></div>\n'
                     '            </div>\n')
        if v.get("note"):
            parts.append(f'            <div class="stamp" id="stamp"><b></b>{_e(v["note"])}</div>\n')
        parts.append('          </div>\n')
        card_in()
        if v.get("title"):
            kick_in()
        tl.append('tl.fromTo("#o1", {opacity:0, x:-40, rotationY:-30, transformPerspective:1200}, {opacity:1, x:0, rotationY:0, duration:.4, ease:"expo.out"}, .14);')
        for i in range(3):
            tl.append(f'tl.fromTo("#c{i}", {{opacity:.15, x:-10}}, {{opacity:1, x:0, duration:.16, ease:"power2.out"}}, {0.3 + 0.07 * i:.2f});')
        # 오른쪽 상자는 왼쪽 상자 자리에서 '모양을 바꾸며' 건너온다(한 물체의 변형)
        tl.append('tl.fromTo("#o2", {opacity:0, x:-260, scale:.7, rotationY:35, transformPerspective:1200}, {opacity:1, x:0, scale:1, rotationY:0, duration:.55, ease:"back.out(1.4)"}, .52);')
        if v.get("note"):
            tl.append('tl.fromTo("#stamp", {opacity:0, y:18, scale:.9}, {opacity:1, y:0, scale:1, duration:.38, ease:"expo.out"}, .95);')

    elif kind == "list":
        items = [str(x) for x in v["items"]][:4]
        if len(items) < 2:
            raise ValueError("list 는 items 2~4개")
        size = _fit(max(items, key=lambda s: len(s.replace(" ", ""))), [(8, 54), (12, 48), (15, 42), (99, 38)])
        gap = round(min(0.28, max(0.14, (D * 0.45) / len(items))), 3)
        parts.append('          <div class="card" id="card"><div class="bar" id="bar"></div><div class="shine" id="shine"></div>\n')
        if v.get("title"):
            parts.append(kick(v["title"]))
        parts.append('            <ul id="ul0">\n')
        for i, it in enumerate(items):
            parts.append(f'              <li id="li{i}"><span class="n" id="n{i}">{i + 1}</span>'
                         f'<span class="it" style="font-size:{size}px">{_e(it)}</span>{CHECK % ("ck%d" % i)}</li>\n')
        parts.append('            </ul>\n          </div>\n')
        card_in()
        if v.get("title"):
            kick_in()
        for i in range(len(items)):
            t = 0.16 + gap * i
            # 차분한 등장(사용자 지시 2026-11-01): 3D 뒤집기·깊이 이동·항목별 다른 위치 금지(어지러움).
            # 모든 줄은 제자리에서 같은 방식으로 살짝 위로(y 14→0) 페이드인, 시간차만 둔다.
            tl.append(f'tl.fromTo("#li{i}", {{opacity:0, y:14}}, '
                      f'{{opacity:1, y:0, duration:.42, ease:"power2.out"}}, {t:.3f});')
            tl.append(f'tl.fromTo("#n{i}", {{opacity:0, scale:.82}}, {{opacity:1, scale:1, duration:.32, ease:"power2.out"}}, {t + 0.04:.3f});')
            tl.append(f'tl.to("#ck{i}", {{strokeDashoffset:0, duration:.24, ease:"power2.out"}}, {t + 0.22:.3f});')

    elif kind == "quote":
        parts.append('          <div class="quote" id="card"><div class="rule" id="qr"></div><div class="qm" id="qm">”</div>\n'
                     f'            <div class="qt" id="qt">{_e(v["quote"])}</div>\n'
                     f'            <div class="who" id="who"><span class="nm">{_e(v.get("speaker", ""))}</span>'
                     f'<span class="role">{_e(v.get("role", ""))}</span></div>\n'
                     '          </div>\n')
        tl.append('tl.fromTo("#card", {opacity:0, y:40, scale:.92, rotationX:12, transformPerspective:1600}, {opacity:1, y:0, scale:1, rotationX:0, duration:.55, ease:"expo.out"}, 0);')
        tl.append('tl.fromTo("#qr", {scaleY:0}, {scaleY:1, duration:.7, ease:"expo.out"}, .1);')
        tl.append('tl.fromTo("#qm", {opacity:0, y:-40, scale:1.4}, {opacity:1, y:0, scale:1, duration:.5, ease:"expo.out"}, .12);')
        tl.append('tl.fromTo("#qt", {opacity:0, clipPath:"inset(0 100% 0 0)"}, {opacity:1, clipPath:"inset(0 0% 0 0)", duration:.85, ease:"power2.inOut"}, .16);')
        tl.append('tl.fromTo("#who", {opacity:0, x:-30}, {opacity:1, x:0, duration:.35, ease:"expo.out"}, .74);')
        tl.append(f'tl.to("#card", {{y:-8, duration:{max(0.5, D - 0.6):.2f}, ease:"sine.inOut"}}, .6);')

    elif kind in ("headline", "kinetic"):
        words = str(v["text"]).split()
        if kind == "headline":
            acc = v.get("accent_word_index")
            acc = (len(words) - 1) if acc is None else int(acc)
            steps = [(7, 150), (10, 132), (13, 116), (99, 100)] if full else [(7, 112), (10, 100), (13, 90), (99, 80)]
            cls, tid = "hl", "hl"
        else:
            acc = len(words) - 1
            steps = [(8, 150), (12, 128), (16, 112), (99, 96)] if full else [(8, 116), (12, 102), (16, 92), (99, 82)]
            cls, tid = "kin", "kin"
        size = _fit(v["text"], steps)
        align = "right" if side == "right" else ("center" if side == "center" else "left")
        box_cls = "" if full else (' class="ribbon"' if side == "center" else ' class="slab"')
        if full:
            parts.append(f'          <div class="ghost" id="gh" style="font-size:{int(size * 1.7)}px;bottom:-{int(size * 1.55)}px;left:-10px">'
                         f'{_e(words[acc])}</div>\n')
        parts.append(f'          <div id="card"{box_cls}>')
        parts.append(f'<div class="{cls}" id="{tid}" style="font-size:{size}px;text-align:{align}">')
        for i, w in enumerate(words):
            if i == acc:
                parts.append(f'<span class="w acc" id="w{i}"><span class="mk" id="mk"></span><span class="wi" id="wi{i}">{_e(w)}</span></span>')
            else:
                parts.append(f'<span class="w" id="w{i}"><span class="wi" id="wi{i}">{_e(w)}</span></span>')
        parts.append('</div></div>\n')
        if full:
            tl.append('tl.fromTo("#gh", {opacity:0, x:-60}, {opacity:1, x:0, duration:1.2, ease:"expo.out"}, 0);')
            tl.append(f'tl.to("#gh", {{x:40, duration:{max(0.5, D - 1.2):.2f}, ease:"none"}}, 1.2);')
        else:
            tl.append('tl.fromTo("#card", {opacity:0, y:30, scale:.94, rotationX:10, transformPerspective:1600}, {opacity:1, y:0, scale:1, rotationX:0, duration:.5, ease:"expo.out"}, 0);')
        if kind == "headline":
            mk_t = 0.12 + 0.07 * len(words)
            for i in range(len(words)):
                # 글자는 아래에서 마스크를 뚫고 올라오듯(튀지 않게) — y + 살짝 기울기
                tl.append(f'tl.fromTo("#wi{i}", {{yPercent:112}}, '
                          f'{{yPercent:0, duration:.62, ease:"expo.out"}}, {0.03 + 0.07 * i:.2f});')
            tl.append(f'tl.fromTo("#mk", {{scaleX:0}}, {{scaleX:1, duration:.34, ease:"power3.inOut"}}, {mk_t:.2f});')
            tl.append(f'tl.fromTo("#w{acc}", {{scale:1}}, {{scale:1.08, duration:.14, yoyo:true, repeat:1, ease:"power2.out"}}, {mk_t + 0.3:.2f});')
        else:
            step = min(D * 0.55, 0.32 * len(words)) / max(1, len(words))
            last_t = 0.02 + step * (len(words) - 1)
            parts.append(_burst("k", 10, tl, last_t + 0.1, radius=280))
            for i in range(len(words)):
                tl.append(f'tl.fromTo("#wi{i}", {{yPercent:112}}, '
                          f'{{yPercent:0, duration:.5, ease:"expo.out"}}, {0.02 + step * i:.2f});')
            tl.append(f'tl.fromTo("#mk", {{scaleX:0}}, {{scaleX:1, duration:.24, ease:"power3.out"}}, {last_t + 0.05:.2f});')
        if not full:
            tl.append(f'tl.to("#card", {{y:-8, duration:{max(0.5, D - 0.6):.2f}, ease:"sine.inOut"}}, .6);')

    elif kind == "chapter":
        idx = int(v.get("index", chapter_index)); tot = int(v.get("total", chapter_total))
        title = str(v.get("title", ""))
        lines = title.split("\n") if "\n" in title else [title]
        parts.append('          <div id="card">\n'
                     f'            <div class="kick" id="lab"><i id="labi"></i>{_e(v.get("kicker", "CHAPTER %02d" % idx))}</div>\n'
                     f'            <div class="bigidx" id="bi">{idx:02d}</div>\n'
                     '            <div class="ctitle" id="ct">' +
                     "".join(f'<div class="mline"><div id="cl{i}">{_e(l)}</div></div>' for i, l in enumerate(lines)) +
                     '</div>\n'
                     '            <div class="prog">' + "".join('<b id="pg%d"%s></b>' % (i, ' class="on"' if i < idx else "") for i in range(tot)) + '</div>\n'
                     '          </div>\n')
        kick_in("lab", 0.05)
        tl.append('tl.fromTo("#bi", {opacity:0, x:-80, scale:1.3, transformOrigin:"left center"}, {opacity:1, x:0, scale:1, duration:.9, ease:"expo.out"}, 0);')
        for i in range(len(lines)):
            tl.append(f'tl.fromTo("#cl{i}", {{yPercent:110}}, {{yPercent:0, duration:.7, ease:"expo.out"}}, {0.25 + 0.12 * i:.2f});')
        for i in range(tot):
            tl.append(f'tl.fromTo("#pg{i}", {{scaleX:0, transformOrigin:"left center"}}, {{scaleX:1, duration:.3, ease:"expo.out"}}, {0.4 + 0.05 * i:.2f});')
        tl.append(f'tl.to("#bi", {{x:24, duration:{max(0.5, D - 0.9):.2f}, ease:"none"}}, .9);')

    parts.append('        </div>\n      </div>\n')  # /wrap /zone
    parts.append("    </div>\n    <script>\n" + FIT_JS + "      const tl = gsap.timeline({ paused: true });\n")
    parts += ["      " + x + "\n" for x in tl]
    parts.append('      window.__timelines = window.__timelines || {};\n'
                 '      window.__timelines["main"] = tl;\n      tl.seek(0);\n    </script>\n  </body>\n</html>\n')
    return "".join(parts)
