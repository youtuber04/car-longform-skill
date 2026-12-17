# -*- coding: utf-8 -*-
"""화이트·블루 프리미엄 테마 모션그래픽 래퍼 (팡피디 V1.0 기본 테마, 처음 만든 곳: 현대차·테슬라 영상).

스킬 공유 파일(card_templates.py / motion_scenes.py)은 고치지 않는다 — 다른 세션이 함께 쓰는 파일이라
여기서 불러온 뒤 실행 중에만 바꿔 끼운다(monkeypatch).
  - 기존 카드 6종(counter/compare/list/quote/headline/kinetic): 노랑·검정 → 흰 카드 + 파랑 글자로 색만 교체
  - 새 종류 4개(전체화면 가능):
      type3d  : 흰 배경 전체화면 타이포그래피, 단어가 3D 로 넘어오며 착지 + 밑줄 스윕 + 흐르는 빛
      stat3d  : 흰 배경 전체화면 3D 입체 숫자 카운트업 (+ 오른쪽에 기울어진 실사 화면, bg 있으면)
      duo3d   : 흰 배경 전체화면 두 실사 화면을 3D 로 마주 세우고 가격·라벨 비교 (media.bg + media.bg2)
      wbars   : 흰 카드 막대그래프 (실사 위 카드, vars.full=true 면 전체화면)
실행: python wb_motion.py <OUT> [--only 3,5] [--force]
"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

SK = Path(__file__).resolve().parent   # 이 스킬의 scripts (원본 국뽕 스킬과 분리)
sys.path.insert(0, str(SK))
import card_templates as ct  # noqa: E402
import motion_scenes as ms   # noqa: E402

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts_pretendard"
import wb_lux  # noqa: E402  (2026-10-26 럭스 6종)
NEW_KINDS = ("type3d", "stat3d", "duo3d", "wbars", "img3d") + wb_lux.LUX_KINDS
FULL_KINDS = ("type3d", "stat3d", "duo3d", "img3d") + wb_lux.LUX_KINDS
ORIG_BUILD = ct.build
ORIG_FONTS = ct.ensure_fonts

# type3d 코너 메모 / 총 파트 수 — scenes.json 의 brandNote / partTotal 로 덮어쓴다(기본값은 폴백).
BRAND_NOTE = "POLESTAR"
PART_TOTAL = 9

BLUE, NAVY, MUTED = "#1A5CFF", "#0B1F4D", "#4A5F8A"

WB_CSS = """
      @font-face { font-family: "Pretendard"; font-weight: 900; src: url("assets/fonts/Pretendard-Black.otf"); }
      @font-face { font-family: "Pretendard"; font-weight: 800; src: url("assets/fonts/Pretendard-ExtraBold.otf"); }
      @font-face { font-family: "Pretendard"; font-weight: 700; src: url("assets/fonts/Pretendard-Bold.otf"); }
      @font-face { font-family: "Pretendard"; font-weight: 600; src: url("assets/fonts/Pretendard-SemiBold.otf"); }
      @font-face { font-family: "Pretendard"; font-weight: 500; src: url("assets/fonts/Pretendard-Medium.otf"); }
      :root { --y: #1A5CFF; --ink: #FFFFFF; --fg: #0B1F4D; --muted: #4A5F8A;
        --disp: "Pretendard", sans-serif; --body: "Pretendard", sans-serif; }
      .card { background: #FFFFFF;   /* 불투명 흰색 고정(2026-11-13 회색 카드 사고) */
        border: 1.5px solid rgba(26,92,255,.22);
        box-shadow: inset 0 2px 0 rgba(255,255,255,.95), 0 34px 90px rgba(8,34,110,.30); }
      .card::before { content: ""; position: absolute; left: 0; top: 0; right: 0; height: 7px; z-index: 3;
        background: linear-gradient(90deg, #1A5CFF 0%, #43A6FF 100%); }
      .shine { background: linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(110,160,255,.16) 50%, rgba(255,255,255,0) 100%); }
      .chip { background: #EAF1FF; border: 1.5px solid rgba(26,92,255,.30); color: #1A5CFF; font-weight: 800; letter-spacing: -.01em; }
      .sub { color: #4A5F8A; font-weight: 600; letter-spacing: -.01em; }
      .tile { color: #fff; background: linear-gradient(145deg, #4D8DFF 0%, #1A5CFF 52%, #0B3FD6 100%);
        box-shadow: 0 22px 54px rgba(26,92,255,.42), inset 0 2px 0 rgba(255,255,255,.45), inset 0 -7px 0 rgba(0,22,96,.32); }
      .tile .num, .tile .pre, .tile .suf, .ov, .qt, .hl, .kin, .qm, li .n, .chev { font-weight: 900; letter-spacing: -.035em; }
      .ring { border-color: rgba(26,92,255,.75); }
      .pt, .spk { display: none; }
      .opt.dim { background: #F1F4FA; border: 1.5px solid #D6DEEC; color: #5A6B8C; }
      .opt.hot { background: linear-gradient(145deg, #4D8DFF, #1A5CFF 55%, #0B3FD6); color: #fff;
        box-shadow: 0 18px 44px rgba(26,92,255,.38), inset 0 2px 0 rgba(255,255,255,.4); }
      .ol { font-weight: 700; }
      .chev { color: #1A5CFF; }
      .stamp { background: #0B1F4D; color: #fff; border: none; font-weight: 800; box-shadow: 0 12px 28px rgba(8,30,90,.32); }
      .idx b { border: 1.5px solid rgba(26,92,255,.30); color: #1A5CFF; background: #F2F6FF; font-weight: 800; }
      li { background: #F5F8FE; border: 1.5px solid #E1E8F5; }
      li .n { background: #1A5CFF; color: #fff; box-shadow: 0 8px 20px rgba(26,92,255,.32); }
      li .it { color: #0B1F4D; font-weight: 800; }
      .bubble { background: rgba(255,255,255,.98); border: 2px solid rgba(26,92,255,.38);
        box-shadow: 0 34px 90px rgba(8,34,110,.30); }
      .bubble .tail { border-top-color: rgba(26,92,255,.38); }
      .qm { color: #1A5CFF; text-shadow: none; }
      .qt { color: #0B1F4D; }
      .who .chip { background: #1A5CFF; color: #fff; border-color: #1A5CFF; }
      .who .role { color: #4A5F8A; font-weight: 600; }
      .hl, .kin { color: #0B1F4D; text-shadow: none; background: rgba(255,255,255,.96); padding: .26em .5em .32em;
        border-radius: 26px; border: 1.5px solid rgba(26,92,255,.22); box-shadow: 0 34px 90px rgba(8,34,110,.30); }
      /* 마지막 단어 하나만 다음 줄로 떨어지지 않게: 폭을 넓히고 두 줄이면 고르게 나눈다(2026-10-24 투싼 영상) */
      .hl { max-width: 1380px; text-wrap: balance; }
      .kin { text-wrap: balance; }
      .w.acc { color: #fff; }
      .mk { background: linear-gradient(90deg, #1A5CFF, #3F8CFF); box-shadow: 0 8px 24px rgba(26,92,255,.42); }
      /* ---- 전체화면 흰 무대(type3d / stat3d / duo3d) ---- */
      .fs { position: absolute; inset: 0; z-index: 3; overflow: hidden;
        background: radial-gradient(ellipse 80% 70% at 50% 35%, #FFFFFF 0%, #F4F7FE 60%, #E8EEFA 100%); }
      .grid { position: absolute; left: -120px; top: -120px; width: 2160px; height: 1320px; z-index: 0;
        background-image: linear-gradient(rgba(26,92,255,.07) 1.5px, transparent 1.5px),
          linear-gradient(90deg, rgba(26,92,255,.07) 1.5px, transparent 1.5px);
        background-size: 96px 96px; }
      .glow { position: absolute; width: 900px; height: 900px; border-radius: 50%; z-index: 1;
        background: radial-gradient(circle, rgba(64,140,255,.20) 0%, rgba(64,140,255,0) 68%); }
      .stage3 { position: absolute; left: 120px; right: 120px; top: 70px; height: 720px; z-index: 5;
        display: flex; flex-direction: column; align-items: center; justify-content: center; perspective: 1700px; }
      .kick { display: inline-flex; align-items: center; gap: 18px; font-weight: 800; font-size: 50px; color: #1A5CFF;
        letter-spacing: .02em; white-space: nowrap; max-width: 100%; overflow: hidden; }
      .kick i { display: inline-block; width: 64px; height: 4px; border-radius: 2px; background: #1A5CFF; }
      .t3 { margin-top: 26px; font-weight: 900; color: #0B1F4D; line-height: 1.16; letter-spacing: -.045em;
        text-align: center; max-width: 1600px; word-break: keep-all; }
      .t3 .w { margin-right: .24em; transform-origin: 50% 100%; }
      .t3 .acc { color: #1A5CFF; background: linear-gradient(180deg, #3F8CFF 0%, #1A5CFF 55%, #0A3BC4 100%);
        -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; padding: 0 .04em; }
      .uline { margin-top: 34px; width: 640px; height: 12px; border-radius: 5px; transform-origin: left center;
        background: linear-gradient(90deg, #1A5CFF, #43A6FF); box-shadow: 0 10px 26px rgba(26,92,255,.35); }
      .t3sub { margin-top: 30px; font-weight: 600; font-size: 56px; color: #4A5F8A; white-space: nowrap; max-width: 100%;
        overflow: hidden; letter-spacing: -.02em; }
      .row3 { display: flex; align-items: center; justify-content: center; gap: 70px; width: 100%; }
      .numbox { display: flex; flex-direction: column; align-items: center; }
      .lab3 { font-weight: 800; font-size: 62px; color: #0B1F4D; white-space: nowrap; max-width: 900px; overflow: hidden; letter-spacing: -.03em; }
      .n3 { margin-top: 10px; display: flex; align-items: baseline; gap: 8px; font-weight: 900; color: #1A5CFF;
        letter-spacing: -.05em; white-space: nowrap; max-width: 960px; overflow: hidden; line-height: 1.05; padding: 0 12px 26px;
        text-shadow: 1px 1px 0 #1650E8, 2px 2px 0 #1447D6, 3px 3px 0 #123FC4, 4px 4px 0 #1037B2, 5px 5px 0 #0E30A0,
          6px 6px 0 #0C2A8E, 7px 7px 0 #0A247C, 8px 8px 0 #081E6A, 18px 26px 34px rgba(8,30,110,.28); }
      .n3 .pre3, .n3 .suf3 { font-size: .46em; }
      .sub3 { margin-top: 8px; font-weight: 600; font-size: 52px; color: #4A5F8A; white-space: nowrap; max-width: 960px; overflow: hidden; }
      .vframe { position: relative; width: 820px; height: 461px; border-radius: 26px; overflow: hidden; background: #0B1F4D;
        border: 6px solid #fff; box-shadow: 0 40px 90px rgba(8,30,110,.35), 0 0 0 1.5px rgba(26,92,255,.25); }
      .vframe video { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
      .duo { display: flex; align-items: flex-start; justify-content: center; gap: 110px; width: 100%; margin-top: 34px; }
      .side3 { display: flex; flex-direction: column; align-items: center; }
      .dl { margin-top: 32px; font-weight: 800; font-size: 54px; color: #0B1F4D; white-space: nowrap; max-width: 760px; overflow: hidden; letter-spacing: -.03em; }
      .dv { margin-top: 8px; font-weight: 900; font-size: 92px; color: #1A5CFF; white-space: nowrap; max-width: 760px; overflow: hidden; letter-spacing: -.04em; }
      .side3.dimmed .dv { color: #6B7FA6; }
      .vs { position: absolute; left: 50%; top: 330px; width: 132px; height: 132px; margin-left: -66px; border-radius: 50%; z-index: 8;
        background: linear-gradient(145deg, #4D8DFF, #1A5CFF 55%, #0B3FD6); color: #fff; font-weight: 900; font-size: 54px;
        display: flex; align-items: center; justify-content: center; box-shadow: 0 20px 50px rgba(26,92,255,.45), 0 0 0 10px rgba(255,255,255,.9); }
      .t3top { font-weight: 900; font-size: 78px; color: #0B1F4D; letter-spacing: -.04em; white-space: nowrap; max-width: 1640px; overflow: hidden; }
      /* 막대그래프 */
      .bars { margin-top: 26px; width: 980px; }
      .brow { display: flex; align-items: center; gap: 22px; margin-top: 18px; }
      .bl { flex: none; width: 250px; font-weight: 800; font-size: 36px; color: #0B1F4D; white-space: nowrap; overflow: hidden; text-align: right; letter-spacing: -.03em; }
      .btrack { flex: 1; height: 58px; border-radius: 14px; background: #E9EEF8; position: relative; overflow: hidden; }
      .bfill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 14px; transform-origin: left center;
        background: linear-gradient(90deg, #9DB3D9, #8AA4D0); }
      .brow.hi .bfill { background: linear-gradient(90deg, #3F8CFF, #1A5CFF 60%, #0B3FD6); box-shadow: 0 10px 24px rgba(26,92,255,.35); }
      .bv { flex: none; width: 230px; font-weight: 900; font-size: 42px; color: #4A5F8A; white-space: nowrap; overflow: hidden; letter-spacing: -.03em; }
      .brow.hi .bv { color: #1A5CFF; }
      .bnote { margin-top: 22px; font-weight: 600; font-size: 30px; color: #6B7FA6; white-space: nowrap; max-width: 100%; overflow: hidden; }
"""

WB_FIT = ct.FIT_JS.replace(
    '[".tile", 1]];',
    '[".tile", 1], [".t3", 2], [".t3sub", 1], [".kick", 1], [".lab3", 1], [".n3", 1], [".sub3", 1],'
    ' [".dl", 1], [".dv", 1], [".t3top", 1], [".bl", 1], [".bv", 1], [".bnote", 1], [".t4", 2], [".s4", 1], [".km", 1],'
    ' [".lxtitle", 1], [".lxsub", 1], [".lxk", 1], [".nm", 1], [".vl", 1], [".pv", 1], [".pl", 1], [".sv", 1], [".sl", 1], [".tk", 1], [".tx", 1], [".lxbig", 1]];')

RECOLOR = [("#FFD21E", BLUE), ("#ffd21e", BLUE), ("rgba(255,210,30", "rgba(26,92,255"),
           ("rgba(255,225,90", "rgba(26,92,255"), ("#141005", "#FFFFFF"), ("#FFF4B8", "#9CC2FF"),
           ("#FFE45C", "#3F8CFF")]
# 2026-11-13: 실사 위 흰 막 금지(사용자 지적 "회색으로 흐리게 가렸다") — 막은 완전 투명, 카드만 불투명 흰색
# 2026-11-13 회색 카드 사고: card_templates 의 _card_in(rotationX·Y + transformPerspective 3D 등장)은 렌더(headless-shell)에서
# 카드가 반투명 회색으로 찍혔다(브라우저 미리보기는 흰색). 공유 파일은 고치지 않고 여기서 덮어쓴다 → 제자리 페이드업만.
def _card_in_flat(tl, side, sel="#card"):
    tl.append(f'tl.fromTo("{sel}", {{opacity:0, y:24, scale:.97}}, {{opacity:1, y:0, scale:1, duration:.5, ease:"power2.out"}}, 0);')
    tl.append('tl.fromTo("#shine", {xPercent:-160}, {xPercent:420, duration:.75, ease:"power2.inOut"}, .32);')


ct._card_in = _card_in_flat
# 목록 줄·번호·비교 카드의 가로 미끄러짐·회전 등장도 제자리 페이드업으로(어지럽게 금지 규칙)
FLAT = [("{opacity:0, x:-50, scale:.92}, {opacity:1, x:0, scale:1, duration:.34, ease:\"expo.out\"}",
         "{opacity:0, y:14}, {opacity:1, y:0, duration:.4, ease:\"power2.out\"}"),
        ("{scale:.3, rotation:-30}, {scale:1, rotation:0, duration:.38, ease:\"back.out(1.4)\"}",
         "{scale:.82}, {scale:1, duration:.32, ease:\"power2.out\"}"),
        ("{opacity:0, x:-40, rotationY:-25}, {opacity:1, x:0, rotationY:0, duration:.36, ease:\"power3.out\"}",
         "{opacity:0, y:14}, {opacity:1, y:0, duration:.36, ease:\"power2.out\"}")]
SHADE = [("rgba(0,0,0,.58)", "rgba(0,0,0,0)"), ("rgba(0,0,0,.32)", "rgba(0,0,0,0)"),
         ("rgba(0,0,0,.6)", "rgba(0,0,0,0)"), ("rgba(0,0,0,.28)", "rgba(0,0,0,0)")]


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _head(page_bg="#000") -> str:
    h = ct.HEAD % {"accent": BLUE, "page_bg": page_bg}
    return h.replace("    </style>", WB_CSS + "    </style>", 1)


def _tail(tl) -> str:
    return ("    </div>\n    <script>\n" + WB_FIT + "      const tl = gsap.timeline({ paused: true });\n"
            + "".join("      " + x + "\n" for x in tl)
            + '      window.__timelines = window.__timelines || {};\n'
              '      window.__timelines["main"] = tl;\n      tl.seek(0);\n    </script>\n  </body>\n</html>\n')


def _root(D) -> str:
    return (f'    <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" '
            f'data-width="1920" data-height="1080">\n')


def _bgvideo(src, start, D, vid="bgv") -> str:
    return (f'      <video id="{vid}" class="clip" src="{_e(src)}" muted playsinline data-start="0" '
            f'data-duration="{D}" data-media-start="{round(float(start), 2)}" data-track-index="0" '
            f'style="position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;z-index:0"></video>\n')


def _stage_open(D) -> str:
    # 흰 무대 + 격자 + 떠다니는 빛 두 개(정지 화면처럼 보이지 않게 끝까지 천천히 움직인다)
    return (f'      <div class="fs clip" id="fs" data-start="0" data-duration="{D}" data-track-index="1">\n'
            '        <div class="grid" id="grid"></div>\n'
            '        <div class="glow" id="g1" style="left:-200px;top:-260px"></div>\n'
            '        <div class="glow" id="g2" style="left:1180px;top:340px"></div>\n')


def _stage_motion(tl, D):
    # 2026-10-26: 흰 무대가 '사진처럼' 멈춰 보인다는 지적 → 격자를 등속(ease none)으로 크게 흘려
    # 프레임이 매 순간 바뀌게(YDIF 유지). 격자 이동 속도는 길이에 비례해 끝까지 꾸준히 움직인다.
    gx = -120.0 * max(1.0, D / 4.0)   # 긴 씬일수록 더 멀리(초당 ~30px 등속)
    gy = -64.0 * max(1.0, D / 4.0)
    tl.append(f'tl.fromTo("#grid", {{x:0, y:0}}, {{x:{gx:.0f}, y:{gy:.0f}, duration:{D}, ease:"none"}}, 0);')
    tl.append(f'tl.fromTo("#g1", {{x:-40, y:-30, scale:1}}, {{x:420, y:210, scale:1.28, duration:{D}, ease:"none"}}, 0);')
    tl.append(f'tl.fromTo("#g2", {{x:40, y:30, scale:1.14}}, {{x:-440, y:-230, scale:.92, duration:{D}, ease:"none"}}, 0);')
    tl.append('tl.fromTo("#fs", {opacity:0}, {opacity:1, duration:.22, ease:"power1.out"}, 0);')


def _words(text, acc):
    words = str(text).split()
    if acc is None:
        acc = len(words) - 1
    out = []
    for i, w in enumerate(words):
        cls = "w acc" if i == int(acc) else "w"
        out.append(f'<span class="{cls}" id="w{i}">{_e(w)}</span>')
    return "".join(out), len(words)


SWISS_CSS = """
      /* type3d v2 — Swiss Motion(lemo-opuscar swiss-motion) + motion-design 규칙:
         왼쪽 정렬 그리드, 거대한 챕터 숫자, 클립 안에서 솟아오르는 단어(페이드·3D 뒤집기 대신), 바운스 없음, 길이 방향으로 자라는 선 */
      .sw { position: absolute; left: 150px; right: 150px; top: 96px; height: 680px; z-index: 5;
        display: flex; flex-direction: column; justify-content: center; align-items: flex-start; transform-origin: 20% 50%; }
      .note { position: absolute; top: 46px; z-index: 6; font-weight: 600; font-size: 24px; letter-spacing: .08em; color: #7D8DAE; white-space: nowrap; }
      .crow { display: flex; align-items: center; gap: 22px; }
      .rule { width: 120px; height: 3px; background: #1A5CFF; transform-origin: left center; }
      .mk2 { display: inline-block; overflow: hidden; vertical-align: bottom; padding: 0 .02em .12em; margin-bottom: -.12em; }
      .km { font-weight: 700; font-size: 40px; color: #1A5CFF; letter-spacing: .04em; white-space: nowrap; max-width: 1400px; overflow: hidden; }
      .chap { display: flex; align-items: center; gap: 56px; }
      .bignum { font-weight: 900; color: #1A5CFF; font-size: 380px; line-height: .82; letter-spacing: -.07em; }
      .vline { width: 3px; height: 300px; background: #C9D5EE; transform-origin: center top; }
      .col { display: flex; flex-direction: column; align-items: flex-start; }
      .t4 { margin-top: 22px; font-weight: 900; color: #0B1F4D; line-height: 1.12; letter-spacing: -.045em; max-width: 1560px; word-break: keep-all; }
      .chap .t4 { max-width: 1060px; }
      .t4 .mk2 { margin-right: .22em; }
      .t4 .acc { color: transparent; -webkit-text-fill-color: transparent; -webkit-background-clip: text; background-clip: text;
        background-image: linear-gradient(100deg, #0A3BC4 0%, #1A5CFF 30%, #5AA9FF 50%, #1A5CFF 70%, #0A3BC4 100%);
        background-size: 220% 100%; }
      .ul2 { margin-top: 30px; width: 560px; height: 10px; border-radius: 5px; transform-origin: left center;
        background: #1A5CFF; }
      /* 실사 위 불투명 흰 판(2026-11-13) — 반투명·흐림·회색 막 금지 */
      .plate { background: #FFFFFF; border-radius: 34px; padding: 54px 72px 58px; max-width: 1620px;
        box-shadow: 0 30px 80px rgba(8,30,110,.28); border-top: 8px solid #1A5CFF; }
      .note.onv { background: #FFFFFF; color: #4A5F8A; padding: 8px 18px; border-radius: 10px; box-shadow: 0 6px 18px rgba(8,30,110,.18); }
      .s4 { margin-top: 26px; font-weight: 600; font-size: 52px; color: #4A5F8A; white-space: nowrap; max-width: 1500px; overflow: hidden; letter-spacing: -.02em; }
"""

def build_type3d(v, D, bg_src=None, bg_start=0.0):
    import re as _re
    tl = []
    kick = str(v.get("kicker", ""))
    mpart = _re.match(r"PART\s*(\d+)", kick)
    size = ct._fit(v["text"], [(8, 190), (12, 160), (16, 136), (22, 118), (99, 102)])
    if mpart:
        size = int(size * 0.86)
    parts = [_head().replace("    </style>", SWISS_CSS + "    </style>", 1), _root(D)]
    if bg_src:
        # 2026-10-25: 흰 무대만 있으면 정지 화면처럼 보인다는 지적 → 움직이는 실사를 깔고 반투명 흰 막을 씌운다
        parts.append(_bgvideo(bg_src, bg_start, D))
        # 2026-11-13: 반투명 흰 막(.42)이 실사를 회색으로 흐리게 만든다는 지적 → 막 없음(투명 무대),
        # 실사는 원래 밝기 그대로, 글자는 불투명 흰 판(.plate) 위에 올린다.
        parts.append(_stage_open(D).replace('class="fs clip" id="fs"',
                                            'class="fs clip" id="fs" style="background:transparent"', 1)
                     .replace('class="grid" id="grid"', 'class="grid" id="grid" style="display:none"')
                     .replace('class="glow" id="g1"', 'class="glow" id="g1" style="display:none"')
                     .replace('class="glow" id="g2"', 'class="glow" id="g2" style="display:none"'))
    else:
        parts.append(_stage_open(D))
    _nc = "note onv" if bg_src else "note"   # 실사 위 작은 글자는 불투명 흰 알약 위에(2026-11-13)
    parts.append('        <div class="%s" id="n1" style="left:150px">%s</div>\n' % (_nc, _e(BRAND_NOTE)))
    if mpart:
        parts.append(f'        <div class="{_nc}" id="n2" style="right:150px">PART {int(mpart.group(1)):02d} / {PART_TOTAL:02d}</div>\n')
    words = str(v["text"]).split()
    acc = v.get("accent_word_index")
    acc = (len(words) - 1) if acc is None else int(acc)
    wh = "".join(f'<span class="mk2"><span class="wi{" acc" if i == acc else ""}" id="w{i}" style="display:inline-block">{_e(w)}</span></span>'
                 for i, w in enumerate(words))
    parts.append('        <div class="sw" id="st">\n')
    if bg_src:   # 실사 위 글자는 불투명 흰 판 위에(2026-11-13 — 반투명 흰 막 금지)
        parts.append('          <div class="plate" id="plate">\n')
    if mpart:
        parts.append(f'          <div class="chap"><span class="mk2"><span class="bignum" id="num" style="display:inline-block">{int(mpart.group(1)):02d}</span></span>'
                     '<div class="vline" id="vl"></div><div class="col">\n')
    if kick:
        parts.append(f'          <div class="crow"><div class="rule" id="rule"></div><span class="mk2"><span class="km" id="kick" style="display:inline-block">{_e(kick)}</span></span></div>\n')
    parts.append(f'          <div class="t4" id="t3" style="font-size:{size}px">{wh}</div>\n')
    parts.append('          <div class="ul2" id="ul"></div>\n')
    if v.get("sub"):
        parts.append(f'          <span class="mk2"><span class="s4" id="t3sub" style="display:inline-block">{_e(v["sub"])}</span></span>\n')
    if mpart:
        parts.append('          </div></div>\n')
    if bg_src:
        parts.append('          </div>\n')
    parts.append('        </div>\n      </div>\n')
    _stage_motion(tl, D)
    if bg_src:
        tl.append('tl.fromTo("#plate", {opacity:0, y:20}, {opacity:1, y:0, duration:.45, ease:"power2.out"}, 0);')
    if bg_src:
        # 1초 이상 정지 금지(2026-10-26): 막을 .42 로 옅게 + 실사 배경을 등속 줌+드리프트로 끝까지 움직이게
        # (느린 줌만으론 '사진 패닝'처럼 보여 YDIF 임계값을 못 넘음 → 줌 폭 키우고 좌우/상하 이동 추가)
        tl.append('tl.fromTo("#bgv", {scale:1.06, x:0, y:0}, {scale:1.20, x:-46, y:-26, duration:%s, ease:"none"}, 0);' % D)
    tl.append('tl.fromTo("#n1", {opacity:0}, {opacity:1, duration:.4, ease:"power1.out"}, .1);')
    if mpart:
        tl.append('tl.fromTo("#n2", {opacity:0}, {opacity:1, duration:.4, ease:"power1.out"}, .1);')
        tl.append('tl.fromTo("#num", {yPercent:105}, {yPercent:0, duration:.7, ease:"power4.out"}, .04);')
        tl.append('tl.fromTo("#vl", {scaleY:0}, {scaleY:1, duration:.55, ease:"power3.inOut"}, .2);')
    if kick:
        tl.append('tl.fromTo("#rule", {scaleX:0}, {scaleX:1, duration:.5, ease:"power3.inOut"}, .06);')
        tl.append('tl.fromTo("#kick", {yPercent:110}, {yPercent:0, duration:.5, ease:"power4.out"}, .14);')
    t0 = 0.26 if kick else 0.12
    for i in range(len(words)):
        tl.append(f'tl.fromTo("#w{i}", {{yPercent:118}}, {{yPercent:0, duration:.62, ease:"power4.out"}}, {t0 + 0.055 * i:.3f});')
    land = t0 + 0.055 * len(words) + 0.3
    tl.append(f'tl.fromTo("#ul", {{scaleX:0}}, {{scaleX:1, duration:.55, ease:"power3.inOut"}}, {land:.2f});')
    if v.get("sub"):
        tl.append(f'tl.fromTo("#t3sub", {{yPercent:110}}, {{yPercent:0, duration:.5, ease:"power4.out"}}, {land + 0.12:.2f});')
    if 0 <= acc < len(words):
        tl.append(f'tl.fromTo("#w{acc}", {{backgroundPosition:"0% 50%"}}, {{backgroundPosition:"100% 50%", duration:{D}, ease:"none"}}, 0);')
    # 끝까지 아주 천천히 다가오는 카메라(정지 프레임 금지)
    tl.append(f'tl.fromTo("#st", {{scale:1}}, {{scale:1.035, duration:{D}, ease:"none"}}, 0);')
    return "".join(parts) + _tail(tl)


def build_stat3d(v, D, bg_src=None, bg_start=0.0):
    tl = []
    end = float(v["end"]); start = float(v.get("start", 0)); dec = int(v.get("decimals", 0))
    COUNT = round(min(1.2, max(0.6, D * 0.3)), 2)
    frames = max(2, int(COUNT * ct.FPS))
    rows = ct._count_rows(start, end, dec, frames)
    longest = len(rows[-1]) + len(str(v.get("prefix", ""))) + len(str(v.get("suffix", ""))) * 0.5
    nsize = 330 if longest <= 4 else (280 if longest <= 6 else (230 if longest <= 8 else 196))
    if bg_src:
        nsize = int(nsize * 0.8)
    parts = [_head(), _root(D), _stage_open(D)]
    parts.append('        <div class="stage3" id="st"><div class="row3">\n')
    parts.append('          <div class="numbox" id="nb">\n')
    if v.get("label"):
        parts.append(f'            <div class="lab3" id="lab">{_e(v["label"])}</div>\n')
    parts.append(f'            <div class="n3" id="n3" style="font-size:{nsize}px"><span class="pre3">{_e(v.get("prefix", ""))}</span>'
                 f'<span id="val">{_e(rows[-1])}</span><span class="suf3">{_e(v.get("suffix", ""))}</span></div>\n')
    parts.append('            <div class="uline" id="ul" style="width:420px;margin-top:4px"></div>\n')
    if v.get("sub"):
        parts.append(f'            <div class="sub3" id="sub">{_e(v["sub"])}</div>\n')
    parts.append('          </div>\n')
    if bg_src:
        parts.append(f'          <div class="vframe" id="vf"><video id="v1" class="clip" src="{_e(bg_src)}" muted playsinline '
                     f'data-start="0" data-duration="{D}" data-media-start="{round(float(bg_start), 2)}" data-track-index="4"></video></div>\n')
    parts.append('        </div></div>\n      </div>\n')
    _stage_motion(tl, D)
    if v.get("label"):
        tl.append('tl.fromTo("#lab", {opacity:0, y:-20}, {opacity:1, y:0, duration:.4, ease:"expo.out"}, .06);')
    tl.append('tl.fromTo("#n3", {opacity:0, z:-300, scale:.82, transformPerspective:1600}, '
              '{opacity:1, z:0, scale:1, duration:.7, ease:"expo.out"}, .1);')
    for i, r in enumerate(rows):
        tl.append('tl.set("#val", {textContent:%s}, %.3f);' % (json.dumps(r, ensure_ascii=False), 0.12 + COUNT * i / frames))
    land = 0.12 + COUNT
    tl.append(f'tl.to("#n3", {{scale:1.06, duration:.12, ease:"power2.out"}}, {land:.2f});')
    tl.append(f'tl.to("#n3", {{scale:1, duration:.34, ease:"back.out(1.6)"}}, {land + 0.12:.2f});')
    tl.append(f'tl.fromTo("#ul", {{scaleX:0}}, {{scaleX:1, duration:.45, ease:"power3.inOut"}}, {land:.2f});')
    if v.get("sub"):
        tl.append(f'tl.fromTo("#sub", {{opacity:0, y:16}}, {{opacity:1, y:0, duration:.4, ease:"power2.out"}}, {land + 0.1:.2f});')
    rest = max(0.5, D - land - 0.5)
    tl.append(f'tl.to("#nb", {{scale:1.04, transformPerspective:1600, duration:{rest:.2f}, ease:"sine.inOut"}}, {land + 0.45:.2f});')
    if bg_src:
        tl.append('tl.fromTo("#vf", {opacity:0, rotationY:-40, x:160, transformPerspective:1800}, '
                  '{opacity:1, rotationY:-16, x:0, duration:.8, ease:"expo.out"}, .2);')
        tl.append(f'tl.to("#vf", {{rotationY:-8, scale:1.04, duration:{max(0.5, D - 1.0):.2f}, ease:"sine.inOut"}}, 1.0);')
    return "".join(parts) + _tail(tl)


def build_duo3d(v, D, bg_src=None, bg_start=0.0):
    tl = []
    src2, st2 = v.get("_bg2"), float(v.get("_bg2_start", 0))
    hot = str(v.get("hot", "right"))
    parts = [_head(), _root(D), _stage_open(D)]
    parts.append('        <div class="stage3" id="st" style="justify-content:flex-start;padding-top:10px">\n')
    if v.get("title"):
        parts.append(f'          <div class="t3top" id="tt">{_e(v["title"])}</div>\n')
    parts.append('          <div class="duo">\n')
    for k, (src, st, lab, val) in enumerate([(bg_src, bg_start, v.get("left_label", ""), v.get("left_value", "")),
                                             (src2, st2, v.get("right_label", ""), v.get("right_value", ""))]):
        dim = " dimmed" if (hot == "right" and k == 0) or (hot == "left" and k == 1) else ""
        parts.append(f'            <div class="side3{dim}" id="sd{k}"><div class="vframe" id="vf{k}">')
        if src:
            parts.append(f'<video id="v{k}" class="clip" src="{_e(src)}" muted playsinline data-start="0" '
                         f'data-duration="{D}" data-media-start="{round(float(st), 2)}" data-track-index="{4 + k}"></video>')
        parts.append(f'</div><div class="dl" id="dl{k}">{_e(lab)}</div><div class="dv" id="dv{k}">{_e(val)}</div></div>\n')
    parts.append('          </div>\n')
    parts.append('        </div>\n        <div class="vs" id="vs">VS</div>\n      </div>\n')
    _stage_motion(tl, D)
    if v.get("title"):
        tl.append('tl.fromTo("#tt", {opacity:0, y:-30}, {opacity:1, y:0, duration:.45, ease:"expo.out"}, .05);')
    tl.append('tl.fromTo("#sd0", {opacity:0, x:-260, rotationY:55, transformPerspective:1800}, {opacity:1, x:0, rotationY:18, duration:.75, ease:"expo.out"}, .12);')
    tl.append('tl.fromTo("#sd1", {opacity:0, x:260, rotationY:-55, transformPerspective:1800}, {opacity:1, x:0, rotationY:-18, duration:.75, ease:"expo.out"}, .3);')
    tl.append('tl.fromTo("#vs", {opacity:0, scale:.2}, {opacity:1, scale:1, duration:.5, ease:"back.out(1.7)"}, .62);')
    for k in range(2):
        tl.append(f'tl.fromTo("#dl{k}", {{opacity:0, y:16}}, {{opacity:1, y:0, duration:.35, ease:"power2.out"}}, {0.7 + 0.12 * k:.2f});')
        tl.append(f'tl.fromTo("#dv{k}", {{opacity:0, y:24, scale:.85}}, {{opacity:1, y:0, scale:1, duration:.45, ease:"back.out(1.5)"}}, {0.85 + 0.15 * k:.2f});')
    rest = max(0.5, D - 1.3)
    tl.append(f'tl.to("#sd0", {{rotationY:10, duration:{rest:.2f}, ease:"sine.inOut"}}, 1.2);')
    tl.append(f'tl.to("#sd1", {{rotationY:-10, duration:{rest:.2f}, ease:"sine.inOut"}}, 1.2);')
    return "".join(parts) + _tail(tl)


def build_wbars(v, D, bg_src=None, bg_start=0.0, side="left"):
    tl = []
    items = v["items"][:5]
    vals = [float(it["value"]) for it in items]
    mx = max(vals) if vals else 1
    hi = int(v.get("highlight", -1))
    full = bool(v.get("full"))
    parts = [_head(), _root(D)]
    if full:
        parts.append(_stage_open(D))
        parts.append('        <div class="stage3" id="st">\n          <div style="transform:scale(1.45);transform-origin:center center">'
                     '<div class="card" id="card" style="box-shadow:0 30px 80px rgba(8,34,110,.18)">\n')
    else:
        if bg_src:
            parts.append(_bgvideo(bg_src, bg_start, D))
        parts.append(ct._shade(side, D).replace("rgba(0,0,0,.58)", "rgba(255,255,255,.34)")
                     .replace("rgba(0,0,0,.32)", "rgba(255,255,255,.14)"))
        justify = {"left": "flex-start", "right": "flex-end"}.get(side, "center")
        parts.append(f'      <div class="zone clip" id="zone" data-start="0" data-duration="{D}" data-track-index="2" '
                     f'style="justify-content:{justify}">\n        <div class="wrap" id="wrap" style="transform:scale(1.1);'
                     f'transform-origin:{"left" if side == "left" else "right"} center">\n'
                     '          <div class="card" id="card">\n')
    parts.append('            <div class="shine" id="shine"></div>\n')
    if v.get("title"):
        parts.append(f'            <div class="chip" id="lab">{_e(v["title"])}</div>\n')
    parts.append('            <div class="bars">\n')
    for i, it in enumerate(items):
        w = max(4.0, 100.0 * vals[i] / mx)
        parts.append(f'              <div class="brow{" hi" if i == hi else ""}" id="br{i}"><div class="bl">{_e(it["label"])}</div>'
                     f'<div class="btrack"><div class="bfill" id="bf{i}" style="width:{w:.1f}%"></div></div>'
                     f'<div class="bv" id="bv{i}">{_e(it.get("display", it["value"]))}</div></div>\n')
    parts.append('            </div>\n')
    if v.get("note"):
        parts.append(f'            <div class="bnote" id="bn">{_e(v["note"])}</div>\n')
    parts.append('          </div>\n')
    parts.append('        </div></div>\n      </div>\n' if full else '        </div>\n      </div>\n')
    if full:
        _stage_motion(tl, D)
        tl.append('tl.fromTo("#card", {opacity:0, y:16}, {opacity:1, y:0, duration:.55, ease:"power2.out"}, .05);')
    else:
        ct._card_in(tl, side)
    if v.get("title"):
        tl.append('tl.fromTo("#lab", {opacity:0, y:14}, {opacity:1, y:0, duration:.28, ease:"power2.out"}, .08);')
    tl.append('tl.fromTo("#shine", {xPercent:-160}, {xPercent:420, duration:.75, ease:"power2.inOut"}, .32);')
    gap = round(min(0.22, max(0.12, (D * 0.4) / max(1, len(items)))), 3)
    for i in range(len(items)):
        t = 0.2 + gap * i
        tl.append(f'tl.fromTo("#br{i}", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.4, ease:"power2.out"}}, {t:.3f});')
        tl.append(f'tl.fromTo("#bf{i}", {{scaleX:0}}, {{scaleX:1, duration:.7, ease:"expo.out"}}, {t + 0.05:.3f});')
        tl.append(f'tl.fromTo("#bv{i}", {{opacity:0}}, {{opacity:1, duration:.3}}, {t + 0.35:.3f});')
    if 0 <= hi < len(items):
        th = 0.2 + gap * len(items) + 0.3
        tl.append(f'tl.fromTo("#br{hi}", {{opacity:1}}, {{opacity:1, duration:.1}}, {th:.2f});')
    if v.get("note"):
        tl.append(f'tl.fromTo("#bn", {{opacity:0, y:10}}, {{opacity:1, y:0, duration:.3}}, {0.3 + gap * len(items):.2f});')
    return "".join(parts) + _tail(tl)


# motion-design 규칙: 만화 같은 바운스 금지 — 오버슈트는 아주 작게(감쇠비 0.72 이상 느낌)
IMG3D_CSS = """
      /* img3d — 흰 무대 위 3D 로 떠 있는 이미지 카드 + 설명 핀 (사용자 지시 2026-10-24: 이미지는 직접 만들고 3D 모션 적용) */
      .i3 { position: absolute; left: 130px; right: 130px; top: 70px; height: 720px; z-index: 5; display: flex; align-items: center; gap: 70px; }
      .i3.rev { flex-direction: row-reverse; }
      .i3txt { flex: 0 0 560px; display: flex; flex-direction: column; align-items: flex-start; }
      .i3t { margin-top: 18px; font-weight: 900; color: #0B1F4D; font-size: 92px; line-height: 1.12; letter-spacing: -.045em; word-break: keep-all; max-width: 560px; text-wrap: balance; }
      .i3s { margin-top: 22px; font-weight: 600; font-size: 40px; color: #4A5F8A; line-height: 1.3; max-width: 560px; word-break: keep-all; }
      .i3stage { flex: 1; height: 100%; position: relative; perspective: 1800px; display: flex; align-items: center; justify-content: center; }
      .i3card { position: relative; width: 980px; height: 552px; border-radius: 30px; }
      .i3img { position: absolute; inset: 0; border-radius: 30px; overflow: hidden; border: 7px solid #fff;
        box-shadow: 0 50px 110px rgba(8,30,110,.32), 0 0 0 1.5px rgba(26,92,255,.22); background: #0B1F4D; }
      .i3img img { width: 100%; height: 100%; object-fit: cover; display: block; }
      .i3ref { position: absolute; left: 0; right: 0; top: 100%; height: 160px; margin-top: 14px; border-radius: 30px; overflow: hidden; opacity: .22;
        -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,.9), rgba(0,0,0,0)); mask-image: linear-gradient(180deg, rgba(0,0,0,.9), rgba(0,0,0,0)); }
      .i3ref img { width: 100%; height: 552px; object-fit: cover; transform: scaleY(-1); transform-origin: top; display: block; }
      .pin { position: absolute; z-index: 9; }
      .pin .dot { position: absolute; left: -13px; top: -13px; width: 26px; height: 26px; border-radius: 50%; background: #1A5CFF;
        box-shadow: 0 0 0 7px rgba(255,255,255,.95), 0 8px 22px rgba(26,92,255,.5); }
      .pin .lab { position: absolute; left: 26px; top: -28px; white-space: nowrap; padding: 10px 20px 12px; border-radius: 14px; background: #fff;
        color: #0B1F4D; font-weight: 800; font-size: 32px; letter-spacing: -.02em; box-shadow: 0 14px 34px rgba(8,30,110,.25); border-left: 6px solid #1A5CFF; }
      .pin.left .lab { left: auto; right: 26px; border-left: none; border-right: 6px solid #1A5CFF; }
"""


def build_img3d(v, D):
    tl = []
    src = v.get("_img")
    rev = v.get("side", "right") == "left"
    pins = v.get("pins") or []
    parts = [_head().replace("    </style>", IMG3D_CSS + "    </style>", 1), _root(D), _stage_open(D)]
    parts.append(f'        <div class="i3{" rev" if rev else ""}" id="st">\n          <div class="i3txt">\n')
    if v.get("kicker"):
        parts.append(f'            <div class="crow" style="display:flex;align-items:center;gap:20px"><div class="rule" id="rule" style="width:110px;height:3px;background:#1A5CFF;transform-origin:left center"></div>'
                     f'<span class="kick" id="kick" style="font-size:38px">{_e(v["kicker"])}</span></div>\n')
    if v.get("title"):
        parts.append(f'            <div class="i3t" id="tt">{_e(v["title"])}</div>\n')
    if v.get("sub"):
        parts.append(f'            <div class="i3s" id="sb">{_e(v["sub"])}</div>\n')
    parts.append('          </div>\n          <div class="i3stage"><div class="i3card" id="cd">\n')
    if src:
        parts.append(f'            <div class="i3img"><img src="{_e(src)}"/></div>\n'
                     f'            <div class="i3ref"><img src="{_e(src)}"/></div>\n')
    for i, p in enumerate(pins[:4]):
        x, y = float(p.get("x", .5)) * 980, float(p.get("y", .5)) * 552
        cls = "pin left" if float(p.get("x", .5)) > 0.62 else "pin"
        parts.append(f'            <div class="{cls}" id="p{i}" style="left:{x:.0f}px;top:{y:.0f}px"><div class="dot"></div><div class="lab">{_e(p.get("text", ""))}</div></div>\n')
    parts.append('          </div></div>\n        </div>\n      </div>\n')
    _stage_motion(tl, D)
    ry0, ry1, ry2 = (40, 14, -6) if not rev else (-40, -14, 6)
    tl.append(f'tl.fromTo("#cd", {{opacity:0, rotationY:{ry0}, rotationX:16, z:-420, transformPerspective:1800}}, '
              f'{{opacity:1, rotationY:{ry1}, rotationX:5, z:0, duration:.9, ease:"expo.out"}}, .05);')
    tl.append(f'tl.to("#cd", {{rotationY:{ry2}, rotationX:-2, duration:{max(0.6, D - 1.0):.2f}, ease:"sine.inOut"}}, .95);')
    if v.get("kicker"):
        tl.append('tl.fromTo("#rule", {scaleX:0}, {scaleX:1, duration:.5, ease:"power3.inOut"}, .1);')
        tl.append('tl.fromTo("#kick", {opacity:0, x:-20}, {opacity:1, x:0, duration:.45, ease:"expo.out"}, .18);')
    if v.get("title"):
        tl.append('tl.fromTo("#tt", {opacity:0, y:46, clipPath:"inset(0 0 100% 0)"}, {opacity:1, y:0, clipPath:"inset(0 0 0% 0)", duration:.65, ease:"power4.out"}, .25);')
    if v.get("sub"):
        tl.append('tl.fromTo("#sb", {opacity:0, y:20}, {opacity:1, y:0, duration:.45, ease:"power2.out"}, .55);')
    for i in range(len(pins[:4])):
        t = 0.9 + 0.32 * i
        tl.append(f'tl.fromTo("#p{i} .dot", {{scale:0}}, {{scale:1, duration:.35, ease:"back.out(1.15)"}}, {t:.2f});')
        tl.append(f'tl.fromTo("#p{i} .lab", {{opacity:0, x:-16}}, {{opacity:1, x:0, duration:.35, ease:"expo.out"}}, {t + 0.08:.2f});')
    return "".join(parts) + _tail(tl)


DEBOUNCE = [("back.out(1.4)", "back.out(1.12)"), ("back.out(1.5)", "back.out(1.12)"),
            ("back.out(1.6)", "back.out(1.15)"), ("back.out(1.7)", "back.out(1.18)")]


def build(kind, v, dur, bg_src=None, bg_start=0.0, side="left", transparent=False):
    page = _build(kind, v, dur, bg_src, bg_start, side, transparent)
    for a, b in DEBOUNCE:
        page = page.replace(a, b)
    return page


def _build(kind, v, dur, bg_src=None, bg_start=0.0, side="left", transparent=False):
    D = round(dur, 3)
    if kind == "type3d":
        return build_type3d(v, D, bg_src, bg_start)
    if kind == "stat3d":
        return build_stat3d(v, D, bg_src, bg_start)
    if kind == "duo3d":
        return build_duo3d(v, D, bg_src, bg_start)
    if kind == "wbars":
        return build_wbars(v, D, bg_src, bg_start, side)
    if kind == "img3d":
        return build_img3d(v, D)
    if kind in wb_lux.LUX_KINDS:
        return wb_lux.build(kind, v, D, bg_src, bg_start, {"e": _e, "ct": ct, "head": _head, "root": _root, "tail": _tail,
                                                          "stage_open": _stage_open, "stage_motion": _stage_motion})
    page = ORIG_BUILD(kind, v, dur, bg_src=bg_src, bg_start=bg_start, side=side, transparent=transparent)
    for a, b in SHADE + FLAT:
        page = page.replace(a, b)
    for a, b in RECOLOR:
        page = page.replace(a, b)
    page = page.replace("    </style>", WB_CSS + "    </style>", 1)
    if kind == "list" and v.get("at"):
        page = _list_nodes(page, v)
    return page


def _list_nodes(page, v):
    """목록 노드별 설명(2026-11-13): 각 줄을 그 줄을 말하는 초(vars.at)에 나타나게 옮기고, 말하는 줄만 파랗게."""
    import re as _re
    at = [float(x) for x in v["at"]]
    pat = _re.compile(r'(tl\.(?:fromTo|to)\("#(?:li|n|x|ck)(\d+)".*, )([\d.]+)(\);)')
    lines = page.split("\n")
    base = {}
    for ln in lines:
        m = pat.search(ln)
        if m:
            i = int(m.group(2)); base[i] = min(base.get(i, 99.0), float(m.group(3)))
    last = -1
    for k, ln in enumerate(lines):
        m = pat.search(ln)
        if m and int(m.group(2)) < len(at):
            i = int(m.group(2))
            lines[k] = ln[:m.start(3)] + "%.3f" % (at[i] + float(m.group(3)) - base[i]) + ln[m.end(3):]
            last = k
    ev = wb_lux.node_events(v, len(base))
    hl = []
    wb_lux.node_highlight(hl, ev or [],
                          lambda i, t: [f'tl.to("#li{i}", {{backgroundColor:"#EAF1FF", borderColor:"rgba(26,92,255,.55)", duration:.3}}, {t + 0.45:.3f});'],
                          lambda i, t: [f'tl.to("#li{i}", {{backgroundColor:"#F5F8FE", borderColor:"#E1E8F5", duration:.3}}, {t:.3f});'])
    if last >= 0 and hl:
        ind = lines[last][:len(lines[last]) - len(lines[last].lstrip())]
        lines[last + 1:last + 1] = [ind + h for h in hl]
    # 2026-11-22: 빈 카드로 시작 금지 — 모든 줄을 처음 1~2초 안에 흐리게(.3) 다 띄우고, 말할 때 진하게(1) 켠다
    if last >= 0:
        ind = lines[last][:len(lines[last]) - len(lines[last].lstrip())]
        pre = []
        for i in sorted(base):
            if i < len(at):
                pre.append(ind + f'tl.fromTo("#li{i}", {{opacity:0, y:14}}, {{opacity:.3, y:0, duration:.35, ease:"power2.out"}}, {0.45 + 0.14 * i:.3f});')
                pre.append(ind + f'tl.to("#li{i}", {{opacity:1, duration:.3, ease:"power2.out"}}, {at[i]:.3f});')
        for k, ln in enumerate(lines):
            m = pat.search(ln)
            if m and ln.lstrip().startswith('tl.fromTo("#li') and int(m.group(2)) < len(at) and "opacity:0" in ln:
                lines[k] = ""   # 원래 '0→1 등장' 대신 위의 흐림→진함으로
        lines[last + 1:last + 1] = pre
    return "\n".join(lines)


def ensure_fonts(proj: Path):
    ok = ORIG_FONTS(proj)
    dst = proj / "assets" / "fonts"
    dst.mkdir(parents=True, exist_ok=True)
    for f in FONTS.glob("*.otf"):
        if not (dst / f.name).is_file():
            shutil.copy2(f, dst / f.name)
    return ok


def prep_bg2(out_dir: Path):
    """duo3d 의 두 번째 실사(media.bg2)·img3d 이미지(media.img)를 프로젝트 assets 로 복사해 vars 에 넣는다."""
    sp = out_dir / "scenes.json"
    data = json.loads(sp.read_text(encoding="utf-8"))
    proj = ms.ensure_project(out_dir)
    changed = False
    for sc in data.get("scenes", []):
        m = sc.get("media") or {}
        if m.get("type") == "motion" and m.get("img"):
            # img3d 이미지(AI 생성·사진·영상 프레임 png/jpg)를 프로젝트 assets 로 복사 → vars._img
            isrc = out_dir / m["img"]
            if isrc.is_file():
                idst = proj / "assets" / "img" / ("%02d%s" % (int(sc["id"]), isrc.suffix.lower()))
                idst.parent.mkdir(parents=True, exist_ok=True)
                if not idst.is_file() or idst.stat().st_size != isrc.stat().st_size:
                    shutil.copy2(isrc, idst)
                m.setdefault("vars", {})["_img"] = "assets/img/%s" % idst.name
                changed = True
            else:
                print("  [warn] %s img 없음: %s" % (sc["id"], m["img"]))
        if m.get("type") == "motion" and m.get("bg2"):
            src = out_dir / m["bg2"]
            if not src.is_file():
                print("  [warn] %s bg2 없음: %s" % (sc["id"], m["bg2"]))
                continue
            dst = proj / "assets" / "bg" / ("%02d_b%s" % (int(sc["id"]), src.suffix.lower()))
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)
            vv = m.setdefault("vars", {})
            vv["_bg2"] = "assets/bg/%s" % dst.name
            vv["_bg2_start"] = float(m.get("bg2_start", 0))
            changed = True
    if changed:
        sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


ct.CARD_KINDS = tuple(ct.CARD_KINDS) + NEW_KINDS
ct.build = build
ct.ensure_fonts = ensure_fonts

if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        _od = Path(sys.argv[1])
        # scenes.json 에서 코너 메모/총 파트 수를 읽어 전역에 반영
        try:
            _d = json.loads((_od / "scenes.json").read_text(encoding="utf-8"))
            BRAND_NOTE = str(_d.get("brandNote") or BRAND_NOTE)
            import re as _re2
            _pt = _d.get("partTotal")
            if not _pt:
                _pt = sum(1 for s in _d.get("scenes", [])
                          if _re2.fullmatch(r"PART \d+", str((s.get("media") or {}).get("vars", {}).get("kicker", "") or "")))
            PART_TOTAL = int(_pt) or PART_TOTAL
        except Exception as _e2:
            print("[warn] brandNote/partTotal 로드 실패:", _e2)
        # 자막 문장을 그대로 글자 카드로 띄우는 모션 금지(사용자 지시 2026-10-31 — '계기판이 선택 품목으로' 같은 카드)
        # chips 금지(사용자 지시 2026-11-01): 칩이 줄마다 들쭉날쭉 놓이고 무대 흐름에 줄 이름이 밀려 어지럽다
        _BANNED_KINDS = {"headline", "kinetic", "chips"}
        try:
            _bad = [s["id"] for s in json.loads((_od / "scenes.json").read_text(encoding="utf-8"))["scenes"]
                    if (s.get("media") or {}).get("type") == "motion" and s["media"].get("kind") in _BANNED_KINDS]
        except Exception:
            _bad = []
        # 모션 비율 10~15% 고정(사용자 지시 2026-10-31) — 15% 를 넘으면 렌더 중단
        # 단, scenes.json 에 "motion_heavy": true 면 설명형(HyperFrames 위주) 영상으로 보고 이 관문을 건너뛴다(사용자 지시 2026-11-22, 전기차 보조금 영상)
        try:
            import wave as _wv
            _doc = json.loads((_od / "scenes.json").read_text(encoding="utf-8"))
            _sc = _doc["scenes"]
            _heavy = bool(_doc.get("motion_heavy"))
            def _dur(s):
                try:
                    _w = _wv.open(str(_od / s["audio"])); return _w.getnframes() / _w.getframerate()
                except Exception:
                    return float(s.get("dur_sec") or 0)
            _tot = sum(_dur(s) for s in _sc) or 1.0
            _mot = sum(_dur(s) for s in _sc if (s.get("media") or {}).get("type") == "motion")
            if not _heavy and _mot / _tot > 0.155:
                print("[중단] 모션 비율 %.0f%% — V2.3 은 10~15%% 고정. 숫자·가격비교·VS·항목정리·연표·막대·실제 인용 중 핵심만 남기고 나머지는 실사로 바꾸세요."
                      % (100 * _mot / _tot))
                sys.exit(2)
        except SystemExit:
            raise
        except Exception:
            pass
        if _bad:
            print("[중단] 금지 모션(headline·kinetic·chips) — 장면 %s 를 데이터형 모션(bignum·price2·versus·matrix·spec·timeline 등)이나 실사(footage)로 바꾸세요."
                  % ",".join(map(str, _bad)))
            sys.exit(2)
        prep_bg2(_od)
        # 대본이 끝날 때까지 모션 유지(2026-11-13): motion_nodes.py 가 media.span_dur(뒤 문장까지 합친 길이)를 넣으면
        # 그 길이로 렌더한다(motion_scenes 는 음성 길이를 쓰므로 그 장면 음성 파일 이름일 때만 길이를 바꿔 준다).
        try:
            _span = {Path(s["audio"]).name: float(s["media"]["span_dur"])
                     for s in json.loads((_od / "scenes.json").read_text(encoding="utf-8"))["scenes"]
                     if (s.get("media") or {}).get("span_dur") and s.get("audio")}
        except Exception:
            _span = {}
        if _span:
            _orig_dur = ms.ffprobe_dur
            ms.ffprobe_dur = lambda p, _o=_orig_dur: _span.get(Path(p).name, None) or _o(p)
    ms._main()
