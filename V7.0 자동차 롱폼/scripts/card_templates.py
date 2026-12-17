# -*- coding: utf-8 -*-
"""모션그래픽 카드 템플릿 v2 — '화려한 노랑 발광' 스타일 (HyperFrames 루트 html 생성).

레퍼런스: 사용자가 준 쇼츠(youtube.com/shorts/sBawrl18I9g) — 검정 + 쨍한 노랑(#FFD21E) 테마.
  노란 발광 테두리 카드 · 모서리 반짝이(✦) · 카드를 훑는 광택 · 3D 로 기울어지며 튀어 들어오는 노란 숫자 타일 ·
  착지 순간 빛 링 확산 + 파티클 · 상단 진행 타일(현재 칸만 노랑) · 항목 옆 ✓ 체크 · 도장처럼 쾅 박히는 라벨 ·
  점선 말풍선 인용 · 핵심 단어 노란 박스 형광펜 · 한 단어씩 튀어나오는 키네틱.
v1(revid.ai '떠 있는 카드')의 원칙은 유지: **실사 위에 내용 크기 카드로만**(화면 전체를 덮지 않음), 좌우 번갈아,
등장은 0.5초 안에, 끝까지 정지 유지. 하단 300px 은 Remotion 자막 자리.
CSS filter·display/visibility 애니메이션은 쓰지 않는다(HyperFrames 규칙) — 발광은 box-shadow/text-shadow 로.
효과음(audio_fx.py)이 맞물리는 시각은 v1 과 같다:
  counter tick 0.12 / compare pop 0.52 / list item i = 0.16+gap*i /
  quote type 0.16 / headline marker 0.12+0.07*n (impact·ding 은 사용 금지) / kinetic word i = 0.02+step*i
transparent=True 면 배경 실사 없이 투명(MOV ProRes 4444) — CapCut 에서 실사 위 별도 레이어.
"""

from __future__ import annotations

import html
import json
import math
import shutil
from pathlib import Path

CARD_KINDS = ("counter", "compare", "list", "quote", "headline", "kinetic")
ACCENT = "#FFD21E"
FPS = 30
SERIF_SRC = [Path(__file__).resolve().parent.parent / "hyperframes" / "assets" / "fonts" / "HANBatangB.ttf",
             Path("C:/Windows/Fonts/HANBatangB.ttf")]


def ensure_fonts(proj: Path):
    dst = proj / "assets" / "fonts" / "HANBatangB.ttf"
    if dst.is_file():
        return True
    for s in SERIF_SRC:
        if s.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, dst)
            return True
    return False


def _e(s) -> str:
    return html.escape(str(s), quote=True)


STAR = ('<svg class="spk" id="%s" viewBox="0 0 24 24" style="%s">'
        '<path d="M12 0 L14.3 9.7 L24 12 L14.3 14.3 L12 24 L9.7 14.3 L0 12 L9.7 9.7 Z" fill="#FFF4B8"/></svg>')
CHECK = ('<svg class="chk" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#FFD21E"/>'
         '<path id="%s" d="M11 21 L17.5 27 L29 14" fill="none" stroke="#141005" stroke-width="5" '
         'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="40" stroke-dashoffset="40"/></svg>')

HEAD = """<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      @font-face { font-family: "Black Han Sans"; src: url("assets/fonts/BlackHanSans-Regular.ttf"); }
      @font-face { font-family: "Gothic A1"; font-weight: 700; src: url("assets/fonts/GothicA1-Bold.ttf"); }
      @font-face { font-family: "Gothic A1"; font-weight: 900; src: url("assets/fonts/GothicA1-Black.ttf"); }
      :root { --y: %(accent)s; --ink: #141005; --fg: #ffffff; --muted: rgba(255,255,255,.78);
        --disp: "Black Han Sans", sans-serif; --body: "Gothic A1", sans-serif; }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1920px; height: 1080px; overflow: hidden; background: %(page_bg)s; }
      #root { position: relative; width: 100%%; height: 100%%; font-family: var(--body); color: var(--fg); }
      .shade { position: absolute; inset: 0; z-index: 1; }
      .zone { position: absolute; left: 110px; right: 110px; top: 90px; height: 690px; z-index: 5;
        display: flex; align-items: center; perspective: 1400px; }
      .wrap { position: relative; }
      /* 노란 발광 테두리 카드 + 안쪽 광택 */
      .card { position: relative; padding: 42px 52px 46px; border-radius: 30px; max-width: 1040px; overflow: hidden;
        background: linear-gradient(160deg, rgba(28,26,16,.94) 0%%, rgba(10,10,8,.90) 100%%);
        border: 2.5px solid rgba(255,210,30,.95);
        box-shadow: 0 0 0 1px rgba(255,210,30,.25), 0 0 54px rgba(255,210,30,.42), 0 40px 90px rgba(0,0,0,.6); }
      .shine { position: absolute; top: -20%%; bottom: -20%%; left: 0; width: 34%%; z-index: 9; pointer-events: none;
        background: linear-gradient(100deg, rgba(255,255,255,0) 0%%, rgba(255,250,220,.22) 50%%, rgba(255,255,255,0) 100%%);
        transform: translateX(-160%%) skewX(-12deg); }
      .chip { display: inline-block; max-width: 100%%; overflow: hidden; padding: 8px 20px 9px; border-radius: 12px; background: rgba(255,210,30,.14);
        border: 1.5px solid rgba(255,210,30,.7); color: var(--y); font-weight: 900; font-size: 34px; white-space: nowrap; }
      .sub { margin-top: 22px; font-weight: 700; font-size: 36px; color: var(--muted); white-space: nowrap; }
      /* 노란 3D 숫자 타일 */
      .tile { position: relative; display: inline-flex; max-width: 100%%; overflow: hidden; align-items: baseline; gap: 10px; margin-top: 22px;
        padding: 18px 46px 22px; border-radius: 28px; color: var(--ink);
        background: linear-gradient(145deg, #FFE75C 0%%, #FFD21E 45%%, #F2B400 100%%);
        box-shadow: 0 0 70px rgba(255,210,30,.55), 0 28px 60px rgba(0,0,0,.55), inset 0 3px 0 rgba(255,255,255,.65),
          inset 0 -6px 0 rgba(160,110,0,.35); transform-origin: center; }
      .tile .num { font-family: var(--disp); font-size: 170px; line-height: 1; letter-spacing: -.02em; white-space: nowrap; font-variant-numeric: tabular-nums; }
      .tile .pre { font-family: var(--disp); font-size: 88px; }
      .tile .suf { font-family: var(--disp); font-size: 74px; }
      .ring { position: absolute; left: 50%%; top: 50%%; width: 260px; height: 260px; margin: -130px 0 0 -130px;
        border-radius: 50%%; border: 8px solid rgba(255,225,90,.95); opacity: 0; z-index: 0; }
      .pt { position: absolute; left: 50%%; top: 50%%; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%%;
        background: #FFE45C; box-shadow: 0 0 14px rgba(255,210,30,.9); opacity: 0; z-index: 0; }
      .spk { position: absolute; width: 44px; height: 44px; z-index: 12; opacity: 0; }
      /* 비교 */
      .pair { margin-top: 26px; display: flex; align-items: center; gap: 22px; width: 900px; }
      /* 두 박스는 같은 폭으로 고정 — 글자가 박스를 밀어내거나 넘치지 않게(글자는 FIT_JS 가 줄인다) */
      .opt { flex: 1 1 0; min-width: 0; padding: 22px 30px 28px; border-radius: 24px; text-align: left; overflow: hidden; }
      .opt.dim { background: rgba(255,255,255,.07); border: 2px solid rgba(255,255,255,.25); }
      .opt.hot { background: linear-gradient(145deg, #FFE75C, #FFD21E 50%%, #F2B400); color: var(--ink);
        box-shadow: 0 0 60px rgba(255,210,30,.55), inset 0 3px 0 rgba(255,255,255,.6); }
      .ol { font-weight: 900; font-size: 30px; opacity: .85; white-space: nowrap; }
      .ov { margin-top: 6px; font-family: var(--disp); line-height: 1.08; white-space: normal; word-break: keep-all; }
      .chev { flex: none; display: flex; gap: 2px; font-family: var(--disp); font-size: 64px; color: var(--y); }
      .chev span { opacity: .15; }
      .stamp { display: inline-block; margin-top: 26px; padding: 10px 24px 12px; border-radius: 12px;
        background: var(--y); color: var(--ink); font-weight: 900; font-size: 36px; white-space: nowrap; max-width: 100%%; overflow: hidden;
        border: 3px solid #141005; box-shadow: 0 10px 30px rgba(0,0,0,.5), 0 0 30px rgba(255,210,30,.45); }
      /* 목록 */
      .idx { display: flex; gap: 10px; margin-top: 18px; }
      .idx b { width: 52px; height: 52px; border-radius: 12px; border: 2px solid rgba(255,210,30,.6);
        display: flex; align-items: center; justify-content: center; font-family: var(--disp); font-size: 28px;
        color: rgba(255,210,30,.8); background: rgba(255,210,30,.06); font-weight: 400; }
      ul { list-style: none; margin-top: 18px; }
      li { display: flex; align-items: center; gap: 20px; margin-top: 14px; padding: 14px 20px 14px 14px; border-radius: 18px;
        background: rgba(255,255,255,.06); border: 1.5px solid rgba(255,255,255,.12); }
      li .n { flex: none; width: 58px; height: 58px; border-radius: 14px; background: var(--y); color: var(--ink);
        font-family: var(--disp); font-size: 34px; display: flex; align-items: center; justify-content: center;
        box-shadow: 0 0 24px rgba(255,210,30,.55); }
      li .it { flex: 1; min-width: 0; font-weight: 900; color: #fff; line-height: 1.2; white-space: normal; word-break: keep-all; }
      .chk { flex: none; width: 44px; height: 44px; }
      /* 인용: 점선 말풍선 */
      .bubble { position: relative; padding: 50px 56px 44px; border-radius: 28px; max-width: 1000px;
        background: rgba(12,12,9,.9); border: 3px dashed rgba(255,210,30,.95);
        box-shadow: 0 0 50px rgba(255,210,30,.35), 0 40px 90px rgba(0,0,0,.6); }
      .bubble .tail { position: absolute; bottom: -26px; left: 90px; width: 0; height: 0;
        border-left: 22px solid transparent; border-right: 22px solid transparent; border-top: 26px solid rgba(255,210,30,.95); }
      .qm { position: absolute; font-family: var(--disp); font-size: 150px; line-height: 1; color: var(--y);
        text-shadow: 0 0 30px rgba(255,210,30,.6); }
      .qt { font-family: var(--disp); font-size: 66px; line-height: 1.3; color: #fff; word-break: keep-all; }
      .who { margin-top: 26px; display: flex; align-items: center; gap: 14px; }
      .who .chip { background: var(--y); color: var(--ink); border-color: var(--y); }
      .who .role { font-weight: 700; font-size: 32px; color: var(--muted); }
      /* 헤드라인·키네틱: 박스 없이 큰 글자 */
      .hl, .kin { position: relative; font-family: var(--disp); line-height: 1.2; color: #fff; word-break: keep-all;
        text-shadow: 0 6px 30px rgba(0,0,0,.85), 0 2px 6px rgba(0,0,0,.9); }
      .hl { max-width: 1100px; }
      .kin { max-width: 1550px; text-align: center; }
      .w { display: inline-block; margin-right: .22em; position: relative; }
      .w.acc { color: var(--ink); text-shadow: none; padding: 0 .14em; isolation: isolate; }
      .mk { position: absolute; left: 0; right: 0; top: .06em; bottom: 0; background: var(--y); border-radius: .12em;
        z-index: -1; transform-origin: left center; box-shadow: 0 0 40px rgba(255,210,30,.6); }
    </style>
  </head>
  <body>
"""


# 모션 원칙(2026-10-23, prompt-motion.com → Cinetic 참고): 글자는 튀지 않고 expo.out 으로 안착, 오버슈트는 진짜 착지(타일·강조·배지)에만 약 5%.
# 글자가 박스를 넘으면 안 된다(사용자 지적 2026-10-22: 닥터X 비교 카드 한글이 박스 밖으로 넘침).
# 글자 수 어림(_fit)은 시작 크기일 뿐 — 렌더 직전에 실제 폭을 재서 박스 안에 들어갈 때까지 줄인다.
# [선택자, 최대 줄 수] — 1 이면 한 줄 요소, 2 이상은 단어 단위 줄바꿈 허용 줄 수.
FIT_JS = """      (function () {
        var RULES = [[".ov", 2], [".it", 2], [".qt", 4], [".hl", 3], [".kin", 2], [".ol", 1], [".chip", 1],
                     [".stamp", 1], [".sub", 1], [".role", 1], [".tile", 1]];
        function fitOne(el, lines) {
          // 배치 폭(scrollWidth/clientWidth)만 본다 — getBoundingClientRect 는 등장 애니메이션(확대·회전)
          // 중간 크기를 재서 글자를 과하게 줄였다(도장 배지가 점처럼 작아짐).
          // 다시 맞출 때는 원래 크기부터 — 자기 자신뿐 아니라 안쪽 요소(단어 span 등)의 글자 크기도 되돌린다.
          // (예전엔 안쪽 요소의 줄어든 크기가 남아 두 번째 측정 때 헤드라인이 점처럼 작아졌다, 2026-10-23)
          var kids = [el].concat(Array.prototype.slice.call(el.querySelectorAll("*")));
          kids.forEach(function (k) {
            if (k.dataset.fs0 === undefined) k.dataset.fs0 = k.style.fontSize || "";
            k.style.fontSize = k.dataset.fs0; });
          var fs = parseFloat(getComputedStyle(el).fontSize) || 40;
          // 잴 때는 transform 을 잠깐 끈다 — fonts.ready 뒤 측정 때는 GSAP 가 단어에 시작 위치·확대를 걸어 둔
          // 상태라 scrollWidth/Height 가 부풀었다. 재고 나면 원래 값으로 되돌린다.
          var saved = kids.map(function (k) { return k.style.transform; });
          kids.forEach(function (k) { k.style.transform = "none"; });
          for (var i = 0; i < 60; i++) {
            var lh = parseFloat(getComputedStyle(el).lineHeight) || fs * 1.2;
            var wide = el.scrollWidth > el.clientWidth + 1;
            var tall = lines > 1 && el.scrollHeight > lh * lines + 2;
            if (!wide && !tall) break;
            fs = fs * 0.94; el.style.fontSize = fs + "px";
            el.querySelectorAll("*").forEach(function (c) {
              var f = parseFloat(getComputedStyle(c).fontSize); if (f > fs) c.style.fontSize = fs + "px"; });
          }
          kids.forEach(function (k, j) { k.style.transform = saved[j]; });
        }
        function fitAll() { RULES.forEach(function (r) {
          document.querySelectorAll(r[0]).forEach(function (el) { fitOne(el, r[1]); }); }); }
        fitAll();
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitAll);
      })();
"""


def _fit(text: str, steps) -> int:
    n = len(str(text).replace(" ", ""))
    for mx, px in steps:
        if n <= mx:
            return px
    return steps[-1][1]


def _shade(side: str, D: float) -> str:
    if side == "left":
        g = "linear-gradient(90deg, rgba(0,0,0,.58) 0%, rgba(0,0,0,.32) 40%, rgba(0,0,0,0) 64%)"
    elif side == "right":
        g = "linear-gradient(270deg, rgba(0,0,0,.58) 0%, rgba(0,0,0,.32) 40%, rgba(0,0,0,0) 64%)"
    else:
        g = "radial-gradient(ellipse 62% 56% at 50% 42%, rgba(0,0,0,.6) 0%, rgba(0,0,0,.28) 60%, rgba(0,0,0,0) 100%)"
    return (f'      <div class="shade clip" id="shade" data-start="0" data-duration="{D}" data-track-index="1" '
            f'style="background:{g}"></div>\n')


def _count_rows(start: float, end: float, decimals: int, frames: int):
    out = []
    for i in range(frames + 1):
        t = i / frames
        e = 1 - (1 - t) ** 3
        out.append(("{:,.%df}" % decimals).format(start + (end - start) * e))
    return out


def _sparkles(prefix: str, spots, tl, t0: float, step: float = 0.07):
    """spots = [(left%, top%, size)] — 카드 둘레 반짝이. 튀어나왔다가 살짝 줄어 반짝이며 남는다."""
    html_ = []
    for i, (x, y, s) in enumerate(spots):
        sid = "%s%d" % (prefix, i)
        html_.append(STAR % (sid, "left:%s;top:%s;width:%dpx;height:%dpx" % (x, y, s, s)))
        t = t0 + step * i
        tl.append(f'tl.fromTo("#{sid}", {{opacity:0, scale:0, rotation:-90}}, {{opacity:1, scale:1.25, rotation:0, duration:.3, ease:"back.out(3)"}}, {t:.2f});')
        tl.append(f'tl.to("#{sid}", {{scale:.8, opacity:.85, duration:.35, ease:"sine.inOut"}}, {t + 0.3:.2f});')
    return "".join(html_)


def _burst(prefix: str, n: int, tl, t: float, radius: int = 230):
    """착지 순간: 빛 링 확산 + 파티클 방사(결정적 각도라 렌더마다 같다)."""
    parts = ['<div class="ring" id="%sring"></div>' % prefix]
    tl.append(f'tl.fromTo("#{prefix}ring", {{opacity:.95, scale:.35}}, {{opacity:0, scale:2.3, duration:.7, ease:"power2.out"}}, {t:.2f});')
    for i in range(n):
        a = 2 * math.pi * i / n + 0.35
        r = radius * (0.75 + 0.35 * ((i * 37) % 10) / 10)
        dx, dy = round(math.cos(a) * r), round(math.sin(a) * r * 0.7)
        pid = "%sp%d" % (prefix, i)
        parts.append('<div class="pt" id="%s"></div>' % pid)
        tl.append(f'tl.fromTo("#{pid}", {{opacity:1, x:0, y:0, scale:1}}, {{opacity:0, x:{dx}, y:{dy}, scale:.4, duration:.75, ease:"power3.out"}}, {t:.2f});')
    return "".join(parts)


def _card_in(tl, side, sel="#card"):
    ry = -32 if side == "left" else (32 if side == "right" else 0)
    tl.append(f'tl.fromTo("{sel}", {{opacity:0, rotationY:{ry}, rotationX:14, scale:.78, transformPerspective:1400}}, '
              f'{{opacity:1, rotationY:0, rotationX:0, scale:1, duration:.5, ease:"expo.out"}}, 0);')
    tl.append('tl.fromTo("#shine", {xPercent:-160}, {xPercent:420, duration:.75, ease:"power2.inOut"}, .32);')


def build(kind: str, v: dict, dur: float, bg_src: str | None = None, bg_start: float = 0.0,
          side: str = "left", transparent: bool = False) -> str:
    if kind not in CARD_KINDS:
        raise ValueError("card 템플릿에 없는 kind: %s" % kind)
    D = round(dur, 3)
    if kind == "kinetic":
        side = "center"
    justify = {"left": "flex-start", "right": "flex-end"}.get(side, "center")
    # 레퍼런스처럼 존재감 있게 25% 키운다(항목 4개 목록은 자막 자리 침범 방지로 12%)
    scale = 1.12 if (kind == "list" and len(v.get("items") or []) >= 4) else 1.25
    origin = {"left": "left center", "right": "right center"}.get(side, "center center")
    parts = [HEAD % {"accent": ACCENT, "page_bg": "transparent" if transparent else "#000"},
             f'    <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" '
             f'data-width="1920" data-height="1080">\n']
    if bg_src and not transparent:
        parts.append(f'      <video id="bgv" class="clip" src="{_e(bg_src)}" muted playsinline data-start="0" '
                     f'data-duration="{D}" data-media-start="{round(bg_start, 2)}" data-track-index="0" '
                     f'style="position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;z-index:0"></video>\n')
    parts.append(_shade(side, D))
    parts.append(f'      <div class="zone clip" id="zone" data-start="0" data-duration="{D}" data-track-index="2" '
                 f'style="justify-content:{justify}">\n'
                 f'        <div class="wrap" id="wrap" style="transform:scale({scale});transform-origin:{origin}">\n')
    tl = []
    if bg_src and not transparent:
        # 2026-10-26: 풀스크린 실사 배경이 소스 정지 구간이면 '사진'처럼 멈춰 보인다는 지적 →
        # 배경을 등속 줌+드리프트로 끝까지 움직여 1초 이상 정지(YDIF<1.2)를 막는다(움직이는 소스 구간과 병행).
        tl.append('tl.fromTo("#bgv", {scale:1.05, x:0, y:0}, {scale:1.18, x:-44, y:-26, duration:%s, ease:"none"}, 0);' % D)

    if kind == "counter":
        end = float(v["end"]); start = float(v.get("start", 0)); dec = int(v.get("decimals", 0))
        COUNT = round(min(1.1, max(0.6, D * 0.3)), 2)
        frames = max(2, int(COUNT * FPS))
        rows = _count_rows(start, end, dec, frames)
        land = 0.12 + COUNT
        parts.append('          <div class="card" id="card"><div class="shine" id="shine"></div>\n')
        if v.get("label"):
            parts.append(f'            <div class="chip" id="lab">{_e(v["label"])}</div><br/>\n')
        parts.append('            <div class="tile" id="tile">' + _burst("b", 12, tl, land) +
                     f'<span class="pre">{_e(v.get("prefix", ""))}</span><span class="num" id="val">{_e(rows[-1])}</span>'
                     f'<span class="suf">{_e(v.get("suffix", ""))}</span></div>\n')
        if v.get("sub"):
            parts.append(f'            <div class="sub" id="sub">{_e(v["sub"])}</div>\n')
        parts.append('          </div>\n')
        parts.append(_sparkles("s", [("-3%", "-6%", 52), ("92%", "8%", 40), ("88%", "78%", 46), ("2%", "82%", 34)], tl, land - 0.05))
        _card_in(tl, side)
        if v.get("label"):
            tl.append('tl.fromTo("#lab", {opacity:0, y:14}, {opacity:1, y:0, duration:.28, ease:"power2.out"}, .08);')
        tl.append('tl.fromTo("#tile", {opacity:0, rotation:-9, scale:.55, y:30}, {opacity:1, rotation:-2, scale:1, y:0, duration:.45, ease:"back.out(1.4)"}, .1);')
        tl.append('tl.set("#val", {textContent:%s}, 0);' % json.dumps(rows[0], ensure_ascii=False))  # 크기는 최종 숫자로 맞춤
        for i, r in enumerate(rows):
            tl.append('tl.set("#val", {textContent:%s}, %.3f);' % (json.dumps(r, ensure_ascii=False), 0.12 + COUNT * i / frames))
        tl.append(f'tl.to("#tile", {{scale:1.12, rotation:0, duration:.12, ease:"power2.out"}}, {land:.2f});')
        tl.append(f'tl.to("#tile", {{scale:1, duration:.32, ease:"back.out(1.4)"}}, {land + 0.12:.2f});')
        if v.get("sub"):
            tl.append(f'tl.fromTo("#sub", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.3, ease:"power2.out"}}, {min(0.6, land):.2f});')

    elif kind == "compare":
        lv, rv = str(v.get("left_value", "")), str(v.get("right_value", ""))
        size = min(_fit(lv, [(4, 100), (6, 82), (8, 66), (99, 54)]), _fit(rv, [(4, 100), (6, 82), (8, 66), (99, 54)]))
        # 짧은 값(공백 빼고 6자 이하)은 줄바꿈 없이 한 줄로 줄인다 — "약 15만 / 명"처럼 끝 글자만 떨어지는 것 방지
        nw = lambda t: ";white-space:nowrap" if len(t.replace(" ", "")) <= 6 else ""
        parts.append('          <div class="card" id="card"><div class="shine" id="shine"></div>\n')
        if v.get("title"):
            parts.append(f'            <div class="chip" id="lab">{_e(v["title"])}</div>\n')
        parts.append('            <div class="pair">\n'
                     f'              <div class="opt dim" id="o1"><div class="ol">{_e(v.get("left_label", ""))}</div>'
                     f'<div class="ov" style="font-size:{size}px{nw(lv)}">{_e(lv)}</div></div>\n'
                     '              <div class="chev" id="chev"><span id="c0">&gt;</span><span id="c1">&gt;</span><span id="c2">&gt;</span></div>\n'
                     f'              <div class="opt hot" id="o2"><div class="ol">{_e(v.get("right_label", ""))}</div>'
                     f'<div class="ov" style="font-size:{size}px{nw(rv)}">{_e(rv)}</div></div>\n'
                     '            </div>\n')
        if v.get("note"):
            parts.append(f'            <div class="stamp" id="stamp">{_e(v["note"])}</div>\n')
        parts.append('          </div>\n')
        parts.append(_sparkles("s", [("95%", "-4%", 48), ("-2%", "70%", 36), ("70%", "92%", 40)], tl, 0.6))
        _card_in(tl, side)
        if v.get("title"):
            tl.append('tl.fromTo("#lab", {opacity:0, y:14}, {opacity:1, y:0, duration:.28, ease:"power2.out"}, .08);')
        tl.append('tl.fromTo("#o1", {opacity:0, x:-40, rotationY:-25}, {opacity:1, x:0, rotationY:0, duration:.36, ease:"power3.out"}, .14);')
        for i in range(3):
            t = 0.3 + 0.07 * i
            tl.append(f'tl.fromTo("#c{i}", {{opacity:.15, x:-10}}, {{opacity:1, x:0, duration:.14, ease:"power2.out"}}, {t:.2f});')
        tl.append('tl.fromTo("#o2", {opacity:0, scale:.5, rotation:6}, {opacity:1, scale:1, rotation:0, duration:.5, ease:"back.out(1.4)"}, .52);')
        tl.append('tl.fromTo("#o2", {boxShadow:"0 0 0px rgba(255,210,30,0)"}, {boxShadow:"0 0 90px rgba(255,210,30,.85)", duration:.3, yoyo:true, repeat:1, ease:"sine.inOut"}, .62);')
        if v.get("note"):
            tl.append('tl.fromTo("#stamp", {opacity:0, scale:2.2, rotation:-14}, {opacity:1, scale:1, rotation:-4, duration:.32, ease:"power4.in"}, .9);')
            tl.append('tl.fromTo("#card", {x:0}, {x:6, duration:.05, yoyo:true, repeat:3, ease:"none"}, 1.22);')

    elif kind == "list":
        items = [str(x) for x in v["items"]][:4]
        if len(items) < 2:
            raise ValueError("list 는 items 2~4개")
        size = _fit(max(items, key=lambda s: len(s.replace(" ", ""))), [(8, 56), (12, 50), (15, 44), (99, 38)])
        gap = round(min(0.28, max(0.14, (D * 0.45) / len(items))), 3)
        parts.append('          <div class="card" id="card"><div class="shine" id="shine"></div>\n')
        if v.get("title"):
            parts.append(f'            <div class="chip" id="lab">{_e(v["title"])}</div>\n')
        parts.append('            <div class="idx">' + "".join('<b id="x%d">%d</b>' % (i, i + 1) for i in range(len(items))) + '</div>\n')
        parts.append('            <ul>\n')
        for i, it in enumerate(items):
            parts.append(f'              <li id="li{i}"><span class="n" id="n{i}">{i + 1}</span>'
                         f'<span class="it" style="font-size:{size}px">{_e(it)}</span>{CHECK % ("ck%d" % i)}</li>\n')
        parts.append('            </ul>\n          </div>\n')
        parts.append(_sparkles("s", [("96%", "-3%", 46), ("-2%", "40%", 34)], tl, 0.4))
        _card_in(tl, side)
        if v.get("title"):
            tl.append('tl.fromTo("#lab", {opacity:0, y:14}, {opacity:1, y:0, duration:.28, ease:"power2.out"}, .08);')
        for i in range(len(items)):
            t = 0.16 + gap * i
            tl.append(f'tl.fromTo("#li{i}", {{opacity:0, x:-50, scale:.92}}, {{opacity:1, x:0, scale:1, duration:.34, ease:"expo.out"}}, {t:.3f});')
            tl.append(f'tl.fromTo("#n{i}", {{scale:.3, rotation:-30}}, {{scale:1, rotation:0, duration:.38, ease:"back.out(1.4)"}}, {t:.3f});')
            tl.append(f'tl.to("#x{i}", {{backgroundColor:"#FFD21E", color:"#141005", borderColor:"#FFD21E", boxShadow:"0 0 24px rgba(255,210,30,.7)", duration:.18}}, {t:.3f});')
            tl.append(f'tl.to("#ck{i}", {{strokeDashoffset:0, duration:.22, ease:"power2.out"}}, {t + 0.2:.3f});')
            tl.append(f'tl.fromTo("#li{i}", {{borderColor:"rgba(255,210,30,.9)"}}, {{borderColor:"rgba(255,255,255,.12)", duration:.45}}, {t + 0.25:.3f});')

    elif kind == "quote":
        parts.append('          <div class="bubble" id="card"><div class="tail"></div>\n'
                     '            <div class="qm" id="qm1" style="left:22px;top:-18px">\u201c</div>\n'
                     '            <div class="qm" id="qm2" style="right:26px;bottom:-70px">\u201d</div>\n'
                     f'            <div class="qt" id="qt">{_e(v["quote"])}</div>\n'
                     f'            <div class="who" id="who"><span class="chip">{_e(v.get("speaker", ""))}</span>'
                     f'<span class="role">{_e(v.get("role", ""))}</span></div>\n'
                     '          </div>\n')
        parts.append(_sparkles("s", [("94%", "-8%", 50), ("-3%", "86%", 38)], tl, 0.75))
        tl.append('tl.fromTo("#card", {opacity:0, scale:.6, rotation:-4, transformOrigin:"15% 100%"}, {opacity:1, scale:1, rotation:0, duration:.48, ease:"expo.out"}, 0);')
        tl.append('tl.fromTo("#qm1", {opacity:0, scale:2, y:-30}, {opacity:1, scale:1, y:0, duration:.32, ease:"expo.out"}, .1);')
        tl.append('tl.fromTo("#qm2", {opacity:0, scale:2, y:30}, {opacity:1, scale:1, y:0, duration:.32, ease:"expo.out"}, .2);')
        tl.append('tl.fromTo("#qt", {opacity:0, clipPath:"inset(0 100% 0 0)"}, {opacity:1, clipPath:"inset(0 0% 0 0)", duration:.8, ease:"power2.inOut"}, .16);')
        tl.append('tl.fromTo("#who", {opacity:0, x:-30}, {opacity:1, x:0, duration:.32, ease:"expo.out"}, .72);')

    elif kind == "headline":
        words = str(v["text"]).split()
        acc = v.get("accent_word_index")
        acc = (len(words) - 1) if acc is None else int(acc)
        size = _fit(v["text"], [(7, 132), (10, 116), (13, 102), (99, 88)])
        parts.append(f'          <div class="hl" id="hl" style="font-size:{size}px;text-align:{"right" if side == "right" else "left"}">')
        for i, w in enumerate(words):
            if i == acc:
                parts.append(f'<span class="w acc" id="w{i}"><span class="mk" id="mk"></span>{_e(w)}</span>')
            else:
                parts.append(f'<span class="w" id="w{i}">{_e(w)}</span>')
        parts.append('</div>\n')
        mk_t = 0.12 + 0.07 * len(words)
        parts.append(_sparkles("s", [("-4%", "-30%", 54), ("96%", "-26%", 42), ("90%", "100%", 46)], tl, mk_t + 0.15))
        for i in range(len(words)):
            tl.append(f'tl.fromTo("#w{i}", {{opacity:0, y:50, scale:1.25, rotation:{-6 if i % 2 else 6}}}, '
                      f'{{opacity:1, y:0, scale:1, rotation:0, duration:.34, ease:"expo.out"}}, {0.03 + 0.07 * i:.2f});')
        tl.append(f'tl.fromTo("#mk", {{scaleX:0}}, {{scaleX:1, duration:.3, ease:"power3.inOut"}}, {mk_t:.2f});')
        tl.append(f'tl.fromTo("#w{acc}", {{scale:1}}, {{scale:1.12, duration:.14, yoyo:true, repeat:1, ease:"power2.out"}}, {mk_t + 0.28:.2f});')

    elif kind == "kinetic":
        words = str(v["text"]).split()
        size = _fit(v["text"], [(8, 140), (12, 122), (16, 108), (99, 94)])
        parts.append(f'          <div class="kin" id="kin" style="font-size:{size}px">')
        for i, w in enumerate(words):
            if i == len(words) - 1:
                parts.append(f'<span class="w acc" id="w{i}"><span class="mk" id="mk"></span>{_e(w)}</span>')
            else:
                parts.append(f'<span class="w" id="w{i}">{_e(w)}</span>')
        parts.append('</div>\n')
        step = min(D * 0.55, 0.32 * len(words)) / max(1, len(words))
        last_t = 0.02 + step * (len(words) - 1)
        parts.append(_burst("k", 10, tl, last_t + 0.1, radius=300))
        parts.append(_sparkles("s", [("4%", "-20%", 50), ("92%", "-14%", 40), ("50%", "96%", 44)], tl, last_t + 0.12))
        for i in range(len(words)):
            tl.append(f'tl.fromTo("#w{i}", {{opacity:0, scale:1.7, y:24, rotation:{-8 if i % 2 else 8}}}, '
                      f'{{opacity:1, scale:1, y:0, rotation:0, duration:.28, ease:"expo.out"}}, {0.02 + step * i:.2f});')
        tl.append(f'tl.fromTo("#mk", {{scaleX:0}}, {{scaleX:1, duration:.22, ease:"power3.out"}}, {last_t + 0.05:.2f});')

    parts.append('        </div>\n      </div>\n')  # /wrap /zone
    parts.append("    </div>\n    <script>\n" + FIT_JS + "      const tl = gsap.timeline({ paused: true });\n")
    parts += ["      " + x + "\n" for x in tl]
    parts.append('      window.__timelines = window.__timelines || {};\n'
                 '      window.__timelines["main"] = tl;\n      tl.seek(0);\n    </script>\n  </body>\n</html>\n')
    return "".join(parts)
