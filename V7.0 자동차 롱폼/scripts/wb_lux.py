# -*- coding: utf-8 -*-
"""화이트·블루 '럭스' 모션 6종 (2026-10-26 테슬라 판매 1위 영상 — 사용자 지시: 이전에 안 쓴 고급스러운 다양한 모션,
컬러 톤앤매너 유지, 심플하면서 고급스럽게).
공통 문법: 흰 무대 + 얇은 선 + 넓은 여백 + 남색 글자 + 파랑 강조 하나 + 오른쪽(또는 왼쪽) 둥근 실사 패널(끝까지 천천히 확대 → 정지 화면 금지).
  bignum   : 거대한 숫자 카운트업(왼쪽 정렬, 에디토리얼) + 라벨·얇은 선·보조 문구          vars: value, unit, label, sub, accent
  rank     : 순위 표(01·02·03) + 얇은 막대가 자라남, 1위만 파랑                           vars: title, items[[이름, 값]], hot, unit
  ring     : 원형 비율 링(stroke 가 그려짐) + 가운데 % 카운트업                             vars: value(0~100), label, sub
  price2   : 두 가격 카드 비교(왼쪽 흐리게·취소선, 오른쪽 파랑) + 얇은 화살표                vars: title, left_label, left_value, right_label, right_value, hot
  spec     : 스펙 시트(라벨 …… 점선이 그려지며 값) + 실사 패널                              vars: title, rows[[라벨, 값]]
  timeline : 가로 타임라인(선이 그려지고 점이 하나씩) + 강조 지점 파동                         vars: title, items[[시점, 설명]], hot
GSAP 렌더 규칙: onUpdate 금지 → 숫자는 tl.set 프레임 미리 계산, filter·visibility 애니메이션 금지, 바운스 back.out ≤1.15.
"""
from __future__ import annotations

import json
import re

LUX_KINDS = ("bignum", "rank", "ring", "price2", "spec", "timeline", "matrix", "versus", "chips")
# 2026-10-28 추가(자율주행 디카스 영상):
#   matrix : 비교표(행 라벨 + 2~3열, 셀은 칩으로 하나씩 켜짐, "가능/불가/O/X" 는 파랑/회색 칩)   vars: title, cols[열 이름], rows[[라벨, 값, 값..]], hot(강조 열 0부터)
#   versus : 두 단어 대결(가운데 VS 원 + 양쪽 큰 글자가 마스크로 솟음, 한쪽 파랑)              vars: left, right, sub, hot("left"/"right")
#   chips  : 그룹별 칩 격자(나라·차종 등이 하나씩 켜짐) + 오른쪽 실사 패널                     vars: title, groups[[그룹명, [항목..]]]

LUX_CSS = """
      /* ---- 럭스 6종 ---- */
      .lx { position: absolute; left: 140px; right: 140px; top: 96px; height: 700px; z-index: 5; display: flex; align-items: center; gap: 80px; }
      .lx.rev { flex-direction: row-reverse; }
      .lxL { flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; }
      .lxk { display: flex; align-items: center; gap: 18px; font-weight: 700; font-size: 34px; color: #1A5CFF; letter-spacing: .02em; white-space: nowrap; max-width: 100%; overflow: hidden; }
      .lxk i { display: inline-block; width: 70px; height: 3px; background: #1A5CFF; transform-origin: left center; }
      .lxbig { margin-top: 18px; display: flex; align-items: baseline; gap: 14px; font-weight: 800; color: #0B1F4D; letter-spacing: -.055em; line-height: .95; white-space: nowrap; }
      .lxbig .u { font-size: .30em; font-weight: 700; color: #1A5CFF; letter-spacing: -.02em; }
      .lxbig.acc .v { color: #1A5CFF; }
      .lxline { margin-top: 34px; width: 100%; max-width: 860px; height: 2px; background: #C9D5EE; position: relative; }
      .lxline b { position: absolute; left: 0; top: -1px; height: 4px; width: 180px; background: #1A5CFF; transform-origin: left center; }
      .lxsub { margin-top: 26px; font-weight: 600; font-size: 40px; color: #4A5F8A; white-space: nowrap; max-width: 100%; overflow: hidden; letter-spacing: -.02em; }
      .lxpan { flex: 0 0 560px; height: 700px; border-radius: 36px; overflow: hidden; position: relative; background: #0B1F4D;
        box-shadow: 0 40px 100px rgba(8,30,110,.26), 0 0 0 1.5px rgba(26,92,255,.18); }
      .lxpan video { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
      .lxpan.wide { flex-basis: 760px; height: 560px; }
      .lxtitle { font-weight: 800; font-size: 54px; color: #0B1F4D; letter-spacing: -.035em; white-space: nowrap; max-width: 100%; overflow: hidden; }
      /* rank */
      .rk { margin-top: 30px; width: 100%; }
      .rr { display: flex; align-items: center; gap: 26px; padding: 22px 0; border-bottom: 2px solid #E3E9F5; }
      .rr .no { flex: none; width: 92px; font-weight: 800; font-size: 46px; color: #9AAACB; letter-spacing: -.02em; }
      .rr .nm { flex: none; width: 330px; font-weight: 800; font-size: 46px; color: #0B1F4D; white-space: nowrap; overflow: hidden; letter-spacing: -.03em; }
      .rr .tr { flex: 1; height: 10px; border-radius: 5px; background: #E9EEF8; position: relative; overflow: hidden; }
      .rr .fl { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 5px; background: #9DB3D9; transform-origin: left center; }
      .rr .vl { flex: none; width: 230px; text-align: right; font-weight: 800; font-size: 46px; color: #4A5F8A; white-space: nowrap; overflow: hidden; letter-spacing: -.03em; }
      .rr.hot .no, .rr.hot .vl { color: #1A5CFF; }
      .rr.hot .fl { background: linear-gradient(90deg, #3F8CFF, #1A5CFF); box-shadow: 0 6px 16px rgba(26,92,255,.35); }
      /* ring */
      .rg { flex: 0 0 600px; height: 600px; position: relative; }
      .rg svg { position: absolute; inset: 0; width: 600px; height: 600px; transform: rotate(-90deg); }
      .rg .pc { position: absolute; inset: 0; display: flex; align-items: baseline; justify-content: center; padding-top: 222px;
        font-weight: 800; font-size: 150px; color: #0B1F4D; letter-spacing: -.05em; white-space: nowrap; }
      .rg .pc small { font-size: 64px; color: #1A5CFF; margin-left: 6px; }
      /* price2 */
      .pz { margin-top: 40px; display: flex; align-items: center; gap: 48px; width: 100%; justify-content: center; }
      .pcard { width: 640px; padding: 44px 50px 50px; border-radius: 30px; background: #fff; position: relative;
        border: 2px solid #E1E8F5; box-shadow: 0 30px 70px rgba(8,30,110,.14); }
      .pcard .pl { font-weight: 700; font-size: 40px; color: #4A5F8A; white-space: nowrap; overflow: hidden; letter-spacing: -.02em; }
      .pcard .pv { margin-top: 16px; font-weight: 800; font-size: 76px; color: #0B1F4D; white-space: nowrap; overflow: hidden; letter-spacing: -.04em; position: relative; display: inline-block; max-width: 100%; }
      .pcard.dim .pv { color: #8A9AB9; }
      .pcard.dim .pv::after { content: ""; position: absolute; left: -4px; right: -4px; top: 52%; height: 5px; background: #8A9AB9; transform-origin: left center; transform: scaleX(var(--k, 1)); }
      .pcard.hot { border-color: #1A5CFF; box-shadow: 0 34px 80px rgba(26,92,255,.26); }
      .pcard.hot .pv { color: #1A5CFF; }
      .pcard.hot::before { content: ""; position: absolute; left: 0; top: 0; right: 0; height: 8px; border-radius: 30px 30px 0 0; background: linear-gradient(90deg, #1A5CFF, #43A6FF); }
      .parr { flex: none; width: 110px; height: 4px; background: #1A5CFF; position: relative; transform-origin: left center; }
      .parr::after { content: ""; position: absolute; right: -4px; top: -11px; border-left: 22px solid #1A5CFF; border-top: 13px solid transparent; border-bottom: 13px solid transparent; }
      /* spec */
      .sp { margin-top: 30px; width: 100%; }
      .sr { display: flex; align-items: baseline; gap: 18px; padding: 20px 0; }
      .sr .sl { flex: none; font-weight: 700; font-size: 44px; color: #4A5F8A; white-space: nowrap; letter-spacing: -.02em; }
      .sr .dt { flex: 1; height: 0; border-bottom: 3px dotted #B5C3DE; transform-origin: left center; margin-bottom: 10px; }
      .sr .sv { flex: none; font-weight: 800; font-size: 50px; color: #0B1F4D; white-space: nowrap; letter-spacing: -.03em; }
      .sr:last-child .sv { color: #1A5CFF; }
      /* timeline */
      .tlw { position: absolute; left: 160px; right: 160px; top: 120px; height: 680px; z-index: 5; }
      .tlw .lxtitle { position: absolute; left: 0; top: 0; }
      .tline { position: absolute; left: 0; right: 0; top: 380px; height: 3px; background: #1A5CFF; transform-origin: left center; }
      .tline.base { background: #D5DEF0; }
      .tnode { position: absolute; top: 380px; width: 0; height: 0; }
      .tnode .d { position: absolute; left: -18px; top: -17px; width: 36px; height: 36px; border-radius: 50%; background: #fff; border: 5px solid #1A5CFF; }
      .tnode.hot .d { background: #1A5CFF; box-shadow: 0 0 0 10px rgba(26,92,255,.14); }
      .tnode .pulse { position: absolute; left: -40px; top: -39px; width: 80px; height: 80px; border-radius: 50%; border: 3px solid rgba(26,92,255,.5); }
      .tnode .tw { position: absolute; left: -200px; width: 400px; text-align: center; }
      .tnode .tw.up { bottom: 48px; }
      .tnode .tw.dn { top: 48px; }
      .tnode .tk { font-weight: 800; font-size: 62px; color: #0B1F4D; letter-spacing: -.03em; white-space: nowrap; }
      .tnode.hot .tk { color: #1A5CFF; }
      .tnode .tx { margin-top: 6px; font-weight: 600; font-size: 38px; color: #4A5F8A; white-space: nowrap; letter-spacing: -.02em; }
      .lxmini { position: absolute; right: 0; top: -20px; width: 380px; height: 214px; border-radius: 22px; overflow: hidden; box-shadow: 0 24px 60px rgba(8,30,110,.22); }
      .lxmini video { width: 100%; height: 100%; object-fit: cover; }
      /* matrix */
      .mxw { position: absolute; left: 150px; right: 150px; top: 110px; height: 690px; z-index: 5; }
      .mxw .lxtitle { margin-bottom: 26px; }
      .mx { width: 100%; border-collapse: separate; border-spacing: 0; }
      .mxh, .mxr { display: flex; align-items: center; gap: 22px; }
      .mxh { padding: 0 0 16px; border-bottom: 3px solid #0B1F4D; }
      .mxh .c, .mxr .c { flex: 1; text-align: center; white-space: nowrap; overflow: hidden; }
      .mxh .l, .mxr .l { flex: 0 0 470px; white-space: nowrap; overflow: hidden; }
      .mxh .c { font-weight: 800; font-size: 46px; color: #4A5F8A; letter-spacing: -.03em; }
      .mxh .c.hot { color: #1A5CFF; }
      .mxr { padding: 18px 0; border-bottom: 2px solid #E3E9F5; }
      .mxr .l { font-weight: 700; font-size: 42px; color: #0B1F4D; letter-spacing: -.03em; }
      .chip { display: inline-block; padding: 10px 26px; border-radius: 40px; font-weight: 800; font-size: 38px; letter-spacing: -.02em;
        background: #F1F5FC; color: #4A5F8A; border: 2px solid #DCE5F4; white-space: nowrap; max-width: 100%; overflow: hidden; }
      .chip.yes { background: #1A5CFF; color: #fff; border-color: #1A5CFF; box-shadow: 0 10px 24px rgba(26,92,255,.28); }
      .chip.no { background: #fff; color: #9AAACB; border-color: #E3E9F5; }
      .mxbar { position: absolute; top: 0; bottom: 0; border-radius: 26px; background: rgba(26,92,255,.06); border: 2px solid rgba(26,92,255,.22); }
      /* versus */
      .vsw { position: absolute; left: 120px; right: 120px; top: 150px; height: 600px; z-index: 5; display: flex; align-items: center; justify-content: center; gap: 70px; }
      .vsd { flex: 1; min-width: 0; text-align: center; overflow: hidden; padding: 10px 0; }
      .vsd .w { display: inline-block; font-weight: 800; color: #8A9AB9; letter-spacing: -.05em; white-space: nowrap; }
      .vsd.hot .w { color: #1A5CFF; }
      .vsd .ul { margin: 22px auto 0; width: 60%; height: 6px; border-radius: 3px; background: #D5DEF0; transform-origin: center; }
      .vsd.hot .ul { background: linear-gradient(90deg, #1A5CFF, #43A6FF); }
      .vso { flex: none; width: 170px; height: 170px; border-radius: 50%; background: #0B1F4D; color: #fff; display: flex; align-items: center; justify-content: center;
        font-weight: 800; font-size: 66px; letter-spacing: -.02em; box-shadow: 0 26px 60px rgba(8,30,110,.35), 0 0 0 14px rgba(26,92,255,.12); }
      .vss { position: absolute; left: 0; right: 0; bottom: -10px; text-align: center; font-weight: 600; font-size: 42px; color: #4A5F8A; white-space: nowrap; }
      /* chips */
      .chg { margin-top: 26px; width: 100%; }
      .chr { display: flex; align-items: center; gap: 18px; padding: 16px 0; border-bottom: 2px solid #E3E9F5; flex-wrap: nowrap; overflow: hidden; }
      .chr .gn { flex: 0 0 300px; font-weight: 800; font-size: 40px; color: #1A5CFF; white-space: nowrap; overflow: hidden; letter-spacing: -.03em; }
      .chr .its { flex: 1; display: flex; gap: 14px; flex-wrap: wrap; }
      .chr .chip { font-size: 34px; padding: 8px 22px; }
"""


def _fit_size(text, base, maxw, per=0.62):
    """글자 수로 대략 폭을 추정해 상자 안에 들어오게 글자 크기를 줄인다(한글≈1em, 숫자·기호≈0.6em)."""
    w = sum(1.0 if ord(ch) > 0x2E80 else per for ch in str(text))
    return int(min(base, maxw / max(1.0, w)))


def _panel(e, src, st, D, cls="lxpan", track=4, vid="pv"):
    if not src:
        return '<div id="pan" style="display:none"></div>'  # 배경 없으면 빈 남색 상자를 띄우지 않는다(2026-11-01 FSD 영상)
    return (f'<div class="{cls}" id="pan"><video id="{vid}" class="clip" src="{e(src)}" muted playsinline data-start="0" '
            f'data-duration="{D}" data-media-start="{round(float(st), 2)}" data-track-index="{track}"></video></div>')


def _panel_motion(tl, D, rev=False):
    x0 = -120 if rev else 120
    # 2026-11-02: 3D 로 꺾여 들어오는 등장 금지(어지럽다) → 제자리 페이드 + 아주 작은 위로 이동
    tl.append('tl.fromTo("#pan", {opacity:0, y:16}, {opacity:1, y:0, duration:.7, ease:"power2.out"}, .08);')
    tl.append(f'tl.fromTo("#pan video", {{scale:1.0}}, {{scale:1.14, duration:{D}, ease:"none"}}, 0);')


def node_events(v, n):
    """노드별 설명 동기화(사용자 지시 2026-11-13 — "모션 그래픽에 있는 노드별로 너가 설명해주면서 모션 그래픽도 그 노드에 따라 변경").
    vars.at = [항목마다 그 항목을 말하기 시작하는 초], vars.focus = [[초, 항목번호], ..](다시 짚을 때).
    motion_nodes.py 가 문장별 음성 길이로 계산해 넣는다. 없으면 None(예전처럼 자동 간격)."""
    at = v.get("at")
    if not at:
        return None
    ev = [(float(at[i]), i) for i in range(min(n, len(at)))]
    ev += [(float(t), int(i)) for t, i in (v.get("focus") or []) if int(i) < n]
    return sorted(ev)


def node_highlight(tl, ev, on, off):
    """지금 말하는 항목만 파랗게 — 다음 항목으로 넘어가면 앞 항목은 원래대로."""
    prev = None
    for t, i in ev:
        if prev is not None and prev != i:
            tl.extend(off(prev, t))
        if prev != i:
            tl.extend(on(i, t))
        prev = i


def _row_on(sel):
    return lambda i, t: [f'tl.to("{sel % i}", {{backgroundColor:"#EAF1FF", boxShadow:"0 0 0 14px #EAF1FF", borderRadius:"10px", duration:.3, ease:"power2.out"}}, {t:.3f});']


def _row_off(sel):
    return lambda i, t: [f'tl.to("{sel % i}", {{backgroundColor:"rgba(234,241,255,0)", boxShadow:"0 0 0 14px rgba(234,241,255,0)", duration:.3, ease:"power2.out"}}, {t:.3f});']


def _count_frames(ct, value_text, COUNT):
    """'11,421' · '4,999' · '5.9' · '35.4' 같은 표시 문자열을 프레임별 문자열로(콤마·소수 유지)."""
    s = str(value_text)
    m = re.fullmatch(r"([\d,]+)(\.(\d+))?", s)
    if not m:
        return [s]
    dec = len(m.group(3) or "")
    end = float(s.replace(",", ""))
    frames = max(2, int(COUNT * ct.FPS))
    rows = ct._count_rows(0, end, dec, frames)
    if "," not in s:
        rows = [r.replace(",", "") for r in rows]
    rows[-1] = s
    return rows


def build(kind, v, D, bg_src, bg_start, ctx):
    e, ct = ctx["e"], ctx["ct"]
    head = ctx["head"]().replace("    </style>", LUX_CSS + "    </style>", 1)
    tl = []
    parts = [head, ctx["root"](D), ctx["stage_open"](D)]
    ctx["stage_motion"](tl, D)
    rev = bool(v.get("rev"))

    if kind == "bignum":
        val, unit = str(v.get("value", "")), str(v.get("unit", ""))
        size = _fit_size(val + unit[:2], 300, 1020)
        parts.append(f'        <div class="lx{" rev" if rev else ""}" id="st"><div class="lxL">\n')
        if v.get("label"):
            parts.append(f'          <div class="lxk" id="kk"><i id="ki"></i><span>{e(v["label"])}</span></div>\n')
        parts.append(f'          <div class="lxbig{" acc" if v.get("accent") else ""}" id="big" style="font-size:{size}px">'
                     f'<span class="v" id="val">{e(val)}</span><span class="u">{e(unit)}</span></div>\n')
        parts.append('          <div class="lxline"><b id="lb"></b></div>\n')
        if v.get("sub"):
            parts.append(f'          <div class="lxsub" id="sb">{e(v["sub"])}</div>\n')
        parts.append('        </div>' + _panel(e, bg_src, bg_start, D) + '</div>\n      </div>\n')
        COUNT = round(min(1.1, max(0.6, D * 0.28)), 2)
        rows = _count_frames(ct, val, COUNT)
        tl.append('tl.fromTo("#ki", {scaleX:0}, {scaleX:1, duration:.5, ease:"power3.inOut"}, .08);')
        tl.append('tl.fromTo("#kk span", {opacity:0, x:-16}, {opacity:1, x:0, duration:.4, ease:"expo.out"}, .16);')
        tl.append('tl.fromTo("#big", {opacity:0, y:60, clipPath:"inset(0 0 100% 0)"}, {opacity:1, y:0, clipPath:"inset(0 0 0% 0)", duration:.7, ease:"power4.out"}, .2);')
        for i, r in enumerate(rows):
            tl.append('tl.set("#val", {textContent:%s}, %.3f);' % (json.dumps(r, ensure_ascii=False), 0.22 + COUNT * i / max(1, len(rows))))
        land = 0.22 + COUNT
        tl.append(f'tl.fromTo("#lb", {{scaleX:0}}, {{scaleX:1, duration:.6, ease:"power3.inOut"}}, {land:.2f});')
        tl.append(f'tl.to("#lb", {{x:680, duration:{max(0.6, D - land - 0.6):.2f}, ease:"sine.inOut"}}, {land + 0.6:.2f});')
        if v.get("sub"):
            tl.append(f'tl.fromTo("#sb", {{opacity:0, y:16}}, {{opacity:1, y:0, duration:.45, ease:"power2.out"}}, {land + 0.1:.2f});')
        tl.append(f'tl.to("#big", {{x:18, duration:{max(0.6, D - land):.2f}, ease:"sine.inOut"}}, {land:.2f});')
        _panel_motion(tl, D, rev)

    elif kind == "rank":
        items = v.get("items", [])[:5]
        hot = int(v.get("hot", 0))
        mx = max(float(x[1]) for x in items) if items else 1
        unit = str(v.get("unit", ""))
        parts.append('        <div class="lx" id="st"><div class="lxL">\n')
        parts.append(f'          <div class="lxtitle" id="tt">{e(v.get("title", ""))}</div>\n          <div class="rk">\n')
        for i, (nm, val) in enumerate(items):
            w = max(6.0, 100.0 * float(val) / mx)
            disp = "{:,}".format(int(val)) if float(val).is_integer() else str(val)
            parts.append(f'            <div class="rr{" hot" if i == hot else ""}" id="r{i}"><div class="no">{i + 1:02d}</div>'
                         f'<div class="nm">{e(nm)}</div><div class="tr"><div class="fl" id="f{i}" style="width:{w:.1f}%"></div></div>'
                         f'<div class="vl">{e(disp)}{e(unit)}</div></div>\n')
        parts.append('          </div>\n        </div>' + _panel(e, bg_src, bg_start, D, cls="lxpan", track=4) + '</div>\n      </div>\n')
        tl.append('tl.fromTo("#tt", {opacity:0, y:-24}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        gap = round(min(0.22, max(0.12, D * 0.25 / max(1, len(items)))), 3)
        for i in range(len(items)):
            t = 0.25 + gap * i
            tl.append(f'tl.fromTo("#r{i}", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.45, ease:"power2.out"}}, {t:.3f});')
            tl.append(f'tl.fromTo("#f{i}", {{scaleX:0}}, {{scaleX:1, duration:.8, ease:"expo.out"}}, {t + 0.08:.3f});')
        th = 0.25 + gap * len(items) + 0.4
        if 0 <= hot < len(items):
            tl.append(f'tl.fromTo("#r{hot}", {{x:0}}, {{x:14, duration:{max(0.6, D - th):.2f}, ease:"sine.inOut"}}, {th:.2f});')
        _panel_motion(tl, D)

    elif kind == "ring":
        val = float(v.get("value", 0))
        R, C = 250, 2 * 3.14159265 * 250
        parts.append(f'        <div class="lx{" rev" if rev else ""}" id="st">\n')
        parts.append(f'          <div class="rg" id="rg"><div id="rgs" style="position:absolute;inset:0"><svg viewBox="0 0 600 600"><circle cx="300" cy="300" r="{R}" fill="none" stroke="#E3E9F5" stroke-width="26"/>'
                     f'<circle id="arc" cx="300" cy="300" r="{R}" fill="none" stroke="#1A5CFF" stroke-width="26" stroke-linecap="round" '
                     f'stroke-dasharray="{C:.1f}" stroke-dashoffset="{C:.1f}"/></svg></div>'
                     f'<div class="pc"><span id="val">{e(("%g" % val))}</span><small>%</small></div></div>\n')
        parts.append('          <div class="lxL">\n')
        if v.get("label"):
            parts.append(f'            <div class="lxtitle" id="tt" style="font-size:{_fit_size(v["label"], 64, 900)}px">{e(v["label"])}</div>\n')
        parts.append('            <div class="lxline"><b id="lb"></b></div>\n')
        if v.get("sub"):
            parts.append(f'            <div class="lxsub" id="sb">{e(v["sub"])}</div>\n')
        if bg_src:
            parts.append('            <div style="margin-top:40px">' + _panel(e, bg_src, bg_start, D, cls="lxpan wide", track=4).replace('class="lxpan wide"', 'class="lxpan wide" style="height:300px;width:534px;flex:none"') + '</div>\n')
        parts.append('          </div>\n        </div>\n      </div>\n')
        COUNT = round(min(1.2, max(0.7, D * 0.3)), 2)
        dec = 1 if not float(val).is_integer() else 0
        frames = max(2, int(COUNT * ct.FPS))
        rows = ct._count_rows(0, val, dec, frames)
        tl.append('tl.fromTo("#rg", {opacity:0, scale:.86}, {opacity:1, scale:1, duration:.8, ease:"expo.out"}, .05);')
        # 2026-10-31 사용자 지시: % 숫자는 절대 기울지 않는다 — 회전은 원(링)만, 숫자(.pc)는 항상 수평
        tl.append('tl.fromTo("#rgs", {rotation:-30}, {rotation:0, duration:.8, ease:"expo.out"}, .05);')
        tl.append(f'tl.fromTo("#arc", {{attr:{{"stroke-dashoffset":{C:.1f}}}}}, {{attr:{{"stroke-dashoffset":{C * (1 - val / 100):.1f}}}, duration:{COUNT:.2f}, ease:"power2.inOut"}}, .3);')
        for i, r in enumerate(rows):
            tl.append('tl.set("#val", {textContent:%s}, %.3f);' % (json.dumps(r, ensure_ascii=False), 0.3 + COUNT * i / frames))
        tl.append('tl.fromTo("#tt", {opacity:0, x:-24}, {opacity:1, x:0, duration:.5, ease:"expo.out"}, .2);')
        tl.append('tl.fromTo("#lb", {scaleX:0}, {scaleX:1, duration:.6, ease:"power3.inOut"}, .45);')
        if v.get("sub"):
            tl.append('tl.fromTo("#sb", {opacity:0, y:14}, {opacity:1, y:0, duration:.45, ease:"power2.out"}, .6);')
        tl.append(f'tl.to("#rgs", {{rotation:6, duration:{max(0.6, D - 1.1):.2f}, ease:"sine.inOut"}}, 1.1);')
        if bg_src:
            tl.append('tl.fromTo("#pan", {opacity:0, y:30}, {opacity:1, y:0, duration:.6, ease:"expo.out"}, .5);')
            tl.append(f'tl.fromTo("#pan video", {{scale:1.0}}, {{scale:1.14, duration:{D}, ease:"none"}}, 0);')

    elif kind == "price2":
        hot = str(v.get("hot", "right"))
        parts.append('        <div class="stage3" id="st" style="justify-content:center">\n')
        if v.get("title"):
            parts.append(f'          <div class="t3top" id="tt" style="font-size:66px">{e(v["title"])}</div>\n')
        parts.append('          <div class="pz">\n')
        for k, (lab, val) in enumerate([(v.get("left_label", ""), v.get("left_value", "")), (v.get("right_label", ""), v.get("right_value", ""))]):
            is_hot = (hot == "left" and k == 0) or (hot == "right" and k == 1)
            parts.append(f'            <div class="pcard {"hot" if is_hot else "dim"}" id="pc{k}"><div class="pl">{e(lab)}</div>'
                         f'<div class="pv" id="pv{k}" style="font-size:{_fit_size(val, 76, 540)}px">{e(val)}</div></div>\n')
            if k == 0:
                parts.append('            <div class="parr" id="ar"></div>\n')
        parts.append('          </div>\n')
        if bg_src:
            parts.append('          <div style="margin-top:44px">' + _panel(e, bg_src, bg_start, D, cls="lxpan", track=4).replace('class="lxpan"', 'class="lxpan" style="width:1330px;height:250px;border-radius:24px"') + '</div>\n')
        parts.append('        </div>\n      </div>\n')
        if v.get("title"):
            tl.append('tl.fromTo("#tt", {opacity:0, y:-26}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        tl.append('tl.fromTo("#pc0", {opacity:0, y:40}, {opacity:1, y:0, duration:.6, ease:"expo.out"}, .18);')
        tl.append('tl.fromTo("#ar", {scaleX:0}, {scaleX:1, duration:.45, ease:"power3.inOut"}, .55);')
        tl.append('tl.fromTo("#pc1", {opacity:0, y:40}, {opacity:1, y:0, duration:.6, ease:"expo.out"}, .7);')
        dimk = 0 if hot != "left" else 1
        tl.append(f'tl.fromTo("#pc{dimk}", {{"--k":0}}, {{"--k":1, duration:.5, ease:"power2.out"}}, 1.0);')
        hotk = 1 - dimk
        tl.append(f'tl.to("#pc{hotk}", {{y:-10, duration:{max(0.6, D - 1.3):.2f}, ease:"sine.inOut"}}, 1.3);')
        if bg_src:
            tl.append('tl.fromTo("#pan", {opacity:0}, {opacity:1, duration:.6}, .9);')
            tl.append(f'tl.fromTo("#pan video", {{scale:1.0}}, {{scale:1.25, duration:{D}, ease:"none"}}, 0);')

    elif kind == "spec":
        rows = v.get("rows", [])[:5]
        if bg_src and D > 8:   # 2026-11-14: 노드별 설명으로 길어진 스펙 카드도 흰 무대만이면 정지 판정 → 불투명 흰 카드 + 바깥 움직이는 실사
            parts.append(f'        <div id="tbg" style="position:absolute;inset:-60px;z-index:1;overflow:hidden">'
                         f'<video class="clip" src="{e(bg_src)}" muted playsinline data-start="0" data-duration="{D}" '
                         f'data-media-start="{round(float(bg_start), 2)}" data-track-index="5" '
                         f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>\n'
                         '        <div style="position:absolute;left:70px;right:70px;top:40px;bottom:190px;z-index:2;background:#FFFFFF;border-radius:34px;border-top:8px solid #1A5CFF;box-shadow:0 30px 80px rgba(8,30,110,.28)"></div>\n')
            tl.append(f'tl.fromTo("#tbg", {{scale:1.08, x:160}}, {{scale:1.38, x:-160, duration:{D}, ease:"none"}}, 0);')  # 고정 카메라 구간도 정지 판정 안 나게 이동 폭 크게
        parts.append(f'        <div class="lx rev" id="st"><div class="lxL">\n')
        parts.append(f'          <div class="lxtitle" id="tt">{e(v.get("title", ""))}</div>\n          <div class="sp">\n')
        for i, (lab, val) in enumerate(rows):
            parts.append(f'            <div class="sr" id="s{i}"><div class="sl">{e(lab)}</div><div class="dt" id="d{i}"></div><div class="sv" id="v{i}">{e(val)}</div></div>\n')
        parts.append('          </div>\n        </div>' + _panel(e, bg_src, bg_start, D) + '</div>\n      </div>\n')
        tl.append('tl.fromTo("#tt", {opacity:0, y:-24}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        gap = round(min(0.3, max(0.16, D * 0.3 / max(1, len(rows)))), 3)
        ev = node_events(v, len(rows))
        if ev:
            node_highlight(tl, ev, _row_on("#s%d"), _row_off("#s%d"))
        for i in range(len(rows)):
            t = (float(v["at"][i]) if ev and i < len(v["at"]) else 0.3 + gap * i)   # 노드별: 그 줄을 말할 때 나타남
            if ev:   # 2026-11-22: 처음부터 모든 줄을 흐리게 보여 주고 말할 때 진하게
                tp = 0.3 + gap * i
                tl.append(f'tl.fromTo("#s{i}", {{opacity:0}}, {{opacity:.3, duration:.4, ease:"power2.out"}}, {tp:.3f});')
                tl.append(f'tl.to("#s{i}", {{opacity:1, duration:.35, ease:"power2.out"}}, {t:.3f});')
                t = tp   # 줄 속 글자는 미리보기 때 함께 그려 둔다(흐린 줄이 비어 보이지 않게)
            tl.append(f'tl.fromTo("#s{i} .sl", {{opacity:0, x:-20}}, {{opacity:1, x:0, duration:.4, ease:"expo.out"}}, {t:.3f});')
            tl.append(f'tl.fromTo("#d{i}", {{scaleX:0}}, {{scaleX:1, duration:.55, ease:"power2.inOut"}}, {t + 0.08:.3f});')
            tl.append(f'tl.fromTo("#v{i}", {{opacity:0, y:12}}, {{opacity:1, y:0, duration:.4, ease:"power2.out"}}, {t + 0.45:.3f});')
        _panel_motion(tl, D, rev=True)

    elif kind == "timeline":
        items = v.get("items", [])[:5]
        n = len(items)
        ev = node_events(v, n)
        hot = -1 if ev else int(v.get("hot", 0))   # 노드별 설명이면 고정 강조 대신 말하는 점이 차례로 파랗게
        if bg_src:   # 정지 방지(2026-10-29) + 2026-11-13: 반투명 흰 막 금지 → 불투명 흰 카드, 바깥으로 움직이는 실사가 보인다
            parts.append(f'        <div id="tbg" style="position:absolute;inset:-60px;z-index:1;overflow:hidden">'
                         f'<video class="clip" src="{e(bg_src)}" muted playsinline data-start="0" data-duration="{D}" '
                         f'data-media-start="{round(float(bg_start), 2)}" data-track-index="5" '
                         f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>\n'
                         '        <div style="position:absolute;left:70px;right:70px;top:56px;bottom:200px;z-index:2;background:#FFFFFF;border-radius:34px;border-top:8px solid #1A5CFF;box-shadow:0 30px 80px rgba(8,30,110,.28)"></div>\n')
            tl.append(f'tl.fromTo("#tbg", {{scale:1.06, x:60}}, {{scale:1.30, x:-60, duration:{D}, ease:"none"}}, 0);')
        parts.append('        <div class="tlw" id="st">\n')
        parts.append(f'          <div class="lxtitle" id="tt">{e(v.get("title", ""))}</div>\n')
        if bg_src:
            parts.append('          ' + _panel(e, bg_src, bg_start, D, cls="lxmini", track=4) + '\n')
        parts.append('          <div class="tline base"></div><div class="tline" id="tln"></div>\n')
        for i, (k_, tx) in enumerate(items):
            x = 100.0 * (i + 0.5) / max(1, n)
            ud = "up" if i % 2 == 0 else "dn"
            parts.append(f'          <div class="tnode{" hot" if i == hot else ""}" id="n{i}" style="left:{x:.1f}%">'
                         f'{"<div class=\"pulse\" id=\"pl\"></div>" if i == hot else ""}<div class="d" id="d{i}"></div>'
                         f'<div class="tw {ud}" id="w{i}"><div class="tk">{e(k_)}</div><div class="tx">{e(tx)}</div></div></div>\n')
        parts.append('        </div>\n      </div>\n')
        tl.append('tl.fromTo("#tt", {opacity:0, y:-24}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        LINE = round(min(1.6, max(0.9, D * 0.35)), 2)
        tl.append(f'tl.fromTo("#tln", {{scaleX:0}}, {{scaleX:1, duration:{LINE:.2f}, ease:"power2.inOut"}}, .25);')
        for i in range(n):
            t = (float(v["at"][i]) if ev and i < len(v["at"]) else 0.25 + LINE * (i + 0.5) / max(1, n))
            if ev:   # 2026-11-22: 빈 카드로 시작 금지 — 처음부터 모든 노드를 흐리게 다 보여 주고, 말할 때 진하게 켠다
                tp = 0.35 + LINE * (i + 0.5) / max(1, n)
                tl.append(f'tl.fromTo("#d{i}", {{scale:0}}, {{scale:1, duration:.35, ease:"back.out(1.12)"}}, {tp:.3f});')
                tl.append(f'tl.fromTo("#w{i}", {{opacity:0, y:{-18 if i % 2 == 0 else 18}}}, {{opacity:.32, y:0, duration:.45, ease:"expo.out"}}, {tp + 0.06:.3f});')
                tl.append(f'tl.to("#w{i}", {{opacity:1, duration:.35, ease:"power2.out"}}, {t:.3f});')
                tl.append(f'tl.fromTo("#d{i}", {{scale:1}}, {{scale:1.3, duration:.18, yoyo:true, repeat:1, ease:"power2.out"}}, {t:.3f});')
                continue
            tl.append(f'tl.fromTo("#d{i}", {{scale:0}}, {{scale:1, duration:.35, ease:"back.out(1.12)"}}, {t:.3f});')
            tl.append(f'tl.fromTo("#w{i}", {{opacity:0, y:{-18 if i % 2 == 0 else 18}}}, {{opacity:1, y:0, duration:.45, ease:"expo.out"}}, {t + 0.06:.3f});')
        if ev:
            node_highlight(tl, ev,
                           lambda i, t: [f'tl.to("#d{i}", {{backgroundColor:"#1A5CFF", boxShadow:"0 0 0 12px rgba(26,92,255,.18)", duration:.3}}, {t + 0.3:.3f});',
                                         f'tl.to("#w{i} .tk", {{color:"#1A5CFF", duration:.3}}, {t + 0.3:.3f});'],
                           lambda i, t: [f'tl.to("#d{i}", {{backgroundColor:"#FFFFFF", boxShadow:"0 0 0 12px rgba(26,92,255,0)", duration:.3}}, {t:.3f});',
                                         f'tl.to("#w{i} .tk", {{color:"#0B1F4D", duration:.3}}, {t:.3f});'])
        else:
            tp = 0.25 + LINE + 0.2
            tl.append(f'tl.fromTo("#pl", {{scale:.6, opacity:.9}}, {{scale:1.8, opacity:0, duration:1.2, repeat:{max(0, int((D - tp) / 1.2))}, ease:"power1.out"}}, {tp:.2f});')
        if bg_src:
            tl.append('tl.fromTo("#pan", {opacity:0, y:-20}, {opacity:1, y:0, duration:.6, ease:"expo.out"}, .3);')
            tl.append(f'tl.fromTo("#pan video", {{scale:1.0}}, {{scale:1.14, duration:{D}, ease:"none"}}, 0);')
        tl.append(f'tl.fromTo("#st", {{x:0}}, {{x:-20, duration:{D}, ease:"none"}}, 0);')

    elif kind == "matrix":
        cols = [str(c) for c in v.get("cols", [])][:3]
        rows = v.get("rows", [])[:5]
        hot = v.get("hot")
        YES = ("가능", "O", "허용", "○")
        NO = ("불가", "X", "금지", "×")
        nc = len(cols)
        if bg_src:   # 2026-11-13: 노드별 설명으로 길어지면 흰 무대만으론 정지 판정 → 불투명 흰 카드 + 바깥으로 움직이는 실사
            parts.append(f'        <div id="tbg" style="position:absolute;inset:-60px;z-index:1;overflow:hidden">'
                         f'<video class="clip" src="{e(bg_src)}" muted playsinline data-start="0" data-duration="{D}" '
                         f'data-media-start="{round(float(bg_start), 2)}" data-track-index="5" '
                         f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>\n'
                         '        <div style="position:absolute;left:70px;right:70px;top:40px;bottom:190px;z-index:2;background:#FFFFFF;border-radius:34px;border-top:8px solid #1A5CFF;box-shadow:0 30px 80px rgba(8,30,110,.28)"></div>\n')
            tl.append(f'tl.fromTo("#tbg", {{scale:1.06, x:60}}, {{scale:1.30, x:-60, duration:{D}, ease:"none"}}, 0);')
        parts.append('        <div class="mxw" id="st">\n')
        parts.append(f'          <div class="lxtitle" id="tt">{e(v.get("title", ""))}</div>\n')
        parts.append('          <div class="mx" style="position:relative">\n')
        parts.append('            <div class="mxh" id="mh"><div class="l"></div>' + "".join(
            f'<div class="c{" hot" if hot == j else ""}">{e(c)}</div>' for j, c in enumerate(cols)) + '</div>\n')
        for i, r in enumerate(rows):
            lab, vals = r[0], list(r[1:1 + nc])
            cells = []
            for j, val in enumerate(vals):
                sv = str(val)
                cls = "yes" if sv in YES else ("no" if sv in NO else ("yes" if hot == j else ""))
                fs = _fit_size(sv, 38, 380 if nc >= 3 else 560)
                cells.append(f'<div class="c"><span class="chip {cls}" id="c{i}_{j}" style="font-size:{fs}px">{e(sv)}</span></div>')
            parts.append(f'            <div class="mxr" id="r{i}"><div class="l" style="font-size:{_fit_size(lab, 42, 460)}px">{e(lab)}</div>{"".join(cells)}</div>\n')
        parts.append('          </div>\n        </div>\n      </div>\n')
        tl.append('tl.fromTo("#tt", {opacity:0, y:-24}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        tl.append('tl.fromTo("#mh", {opacity:0, y:-12}, {opacity:1, y:0, duration:.45, ease:"expo.out"}, .2);')
        gap = round(min(0.32, max(0.16, D * 0.4 / max(1, len(rows)))), 3)
        ev = node_events(v, len(rows))
        if ev:
            node_highlight(tl, ev, _row_on("#r%d"), _row_off("#r%d"))
        for i, r in enumerate(rows):
            t = (float(v["at"][i]) if ev and i < len(v["at"]) else 0.4 + gap * i)
            if ev:   # 2026-11-22: 처음부터 모든 줄을 흐리게 보여 주고 말할 때 진하게
                tl.append(f'tl.fromTo("#r{i}", {{opacity:0}}, {{opacity:.3, duration:.4, ease:"power2.out"}}, {0.4 + gap * i:.3f});')
                tl.append(f'tl.to("#r{i}", {{opacity:1, duration:.35, ease:"power2.out"}}, {t:.3f});')
                t = 0.4 + gap * i   # 줄 속 글자는 미리보기 때 함께 그려 둔다
            tl.append(f'tl.fromTo("#r{i} .l", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.4, ease:"power2.out"}}, {t:.3f});')
            for j in range(min(nc, len(r) - 1)):
                tl.append(f'tl.fromTo("#c{i}_{j}", {{opacity:0, y:14}}, {{opacity:1, y:0, duration:.4, ease:"power2.out"}}, {t + 0.12 + 0.09 * j:.3f});')

    elif kind == "versus":
        L, R = str(v.get("left", "")), str(v.get("right", ""))
        hot = str(v.get("hot", "right"))
        fs = min(_fit_size(L, 170, 700), _fit_size(R, 170, 700))
        # 흰 무대만 있으면 정지로 측정됨(2026-10-29) → 뒤에 실사 배경을 깔고 흰 베일 + 등속 줌·팬
        if bg_src:
            parts.append(f'        <div id="vbg" style="position:absolute;inset:-60px;z-index:1;overflow:hidden">'
                         f'<video class="clip" src="{e(bg_src)}" muted playsinline data-start="0" data-duration="{D}" '
                         f'data-media-start="{round(float(bg_start), 2)}" data-track-index="4" '
                         f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>\n'
                         '        <div style="position:absolute;left:70px;right:70px;top:56px;bottom:200px;z-index:2;background:#FFFFFF;border-radius:34px;border-top:8px solid #1A5CFF;box-shadow:0 30px 80px rgba(8,30,110,.28)"></div>\n')
            tl.append(f'tl.fromTo("#vbg", {{scale:1.04, x:-30}}, {{scale:1.20, x:30, duration:{D}, ease:"none"}}, 0);')
        parts.append('        <div class="vsw" id="st">\n')
        parts.append(f'          <div class="vsd{" hot" if hot == "left" else ""}" id="vl"><div class="w" id="wl" style="font-size:{fs}px">{e(L)}</div><div class="ul" id="ul"></div></div>\n')
        parts.append('          <div class="vso" id="vo">VS</div>\n')
        parts.append(f'          <div class="vsd{" hot" if hot == "right" else ""}" id="vr"><div class="w" id="wr" style="font-size:{fs}px">{e(R)}</div><div class="ul" id="ur"></div></div>\n')
        if v.get("sub"):
            parts.append(f'          <div class="vss" id="sb">{e(v["sub"])}</div>\n')
        parts.append('        </div>\n      </div>\n')
        tl.append('tl.fromTo("#vo", {scale:0}, {scale:1, duration:.6, ease:"back.out(1.12)"}, .1);')
        tl.append('tl.fromTo("#wl", {yPercent:112}, {yPercent:0, duration:.7, ease:"power4.out"}, .25);')
        tl.append('tl.fromTo("#wr", {yPercent:112}, {yPercent:0, duration:.7, ease:"power4.out"}, .38);')
        tl.append('tl.fromTo("#ul", {scaleX:0}, {scaleX:1, duration:.5, ease:"power3.inOut"}, .7);')
        tl.append('tl.fromTo("#ur", {scaleX:0}, {scaleX:1, duration:.5, ease:"power3.inOut"}, .8);')
        if v.get("sub"):
            tl.append('tl.fromTo("#sb", {opacity:0, y:16}, {opacity:1, y:0, duration:.45, ease:"power2.out"}, 1.0);')
        tl.append(f'tl.to("#vo", {{scale:1.06, duration:{max(0.6, D - 0.8):.2f}, ease:"sine.inOut"}}, .8);')

    elif kind == "chips":
        groups = v.get("groups", [])[:5]
        parts.append('        <div class="lx" id="st"><div class="lxL">\n')
        parts.append(f'          <div class="lxtitle" id="tt">{e(v.get("title", ""))}</div>\n          <div class="chg">\n')
        k = 0
        order = []
        for i, (gn, its) in enumerate(groups):
            chips = []
            for it in its[:6]:
                chips.append(f'<span class="chip yes" id="h{k}">{e(it)}</span>')
                order.append((i, k))
                k += 1
            parts.append(f'            <div class="chr" id="g{i}"><div class="gn">{e(gn)}</div><div class="its">{"".join(chips)}</div></div>\n')
        parts.append('          </div>\n        </div>' + _panel(e, bg_src, bg_start, D, cls="lxpan", track=4).replace('class="lxpan"', 'class="lxpan" style="flex-basis:440px;height:600px"') + '</div>\n      </div>\n')
        tl.append('tl.fromTo("#tt", {opacity:0, y:-24}, {opacity:1, y:0, duration:.5, ease:"expo.out"}, .05);')
        for i in range(len(groups)):
            tl.append(f'tl.fromTo("#g{i} .gn", {{opacity:0, x:-20}}, {{opacity:1, x:0, duration:.4, ease:"expo.out"}}, {0.25 + 0.12 * i:.3f});')
        gap = round(min(0.12, max(0.05, D * 0.45 / max(1, k))), 3)
        for n, (i, kk) in enumerate(order):
            tl.append(f'tl.fromTo("#h{kk}", {{opacity:0, scale:.6}}, {{opacity:1, scale:1, duration:.32, ease:"back.out(1.12)"}}, {0.4 + gap * n:.3f});')
        _panel_motion(tl, D)
    # 정지 화면 금지(2026-10-26): 애니메이션이 끝난 뒤에도 무대 전체가 끝까지 천천히 다가오고 옆으로 흐른다
    if kind != "timeline":
        tl.append(f'tl.fromTo("#st", {{scale:1, x:0}}, {{scale:1.07, x:-26, duration:{D}, ease:"none"}}, 0);')
    return "".join(parts) + ctx["tail"](tl)
