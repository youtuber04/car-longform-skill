#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HyperFrames 모션그래픽 장면 렌더 → Remotion 영상 중간에 끼울 mp4 생성.

scenes.json 에서 media.type == "motion" 인 씬을 찾아, 씬마다 HyperFrames 루트 화면
(SKILL_DIR/hyperframes 템플릿 + registry 블록)을 만들고 **그 씬 TTS 길이**로 렌더한다.
결과: OUT/media/NN.mp4, media.src 기입. Remotion 은 이 mp4 를 일반 클립처럼 재생하고
그 위에 TTS·자막을 그대로 얹는다(모션 클립 자체는 무음).

kind 별 vars (media.vars) — 자세한 선택 기준은 references/motion-graphics.md:
  counter  : label, sub, end, start(0), decimals(0), prefix(""), suffix("")   → registry count-up(소수점 수정본)
  bars     : title, subtitle, labels[], values[], valueLabels[], highlight, source → news-bars
  line     : title, subtitle, labels[], values[], valueLabels[], source        → news-line(추세선)
  compare  : title, left_label, left_value, right_label, right_value, note    → news-compare(전후 비교)
  quote    : quote, speaker, role                                             → news-quote(발언 인용)
  list     : title, items[2~4]                                                → news-list(핵심 포인트)
  headline : text, accent_word_index                                          → registry headline-slam(한글 폭 보정)
  kinetic  : text                                                             → registry kinetic-center-build(단어 빌드)
선택: media.bg = OUT 기준 실사 영상 경로(예 "footage/crowd.mp4"), media.bg_start = 시작 초
      → 실사를 어둡게 깔고 그 위에 모션(지루함 방지·실사 존재감 유지).
마지막에 실제 TTS 길이 기준 모션 비율을 재서 scenes.json 의 motionRatio 와 비교해 보고한다.

CLI:
  python motion_scenes.py <OUT_dir>             # 아직 없는 motion 씬만 렌더
  python motion_scenes.py <OUT_dir> --only 9,35 --force
  python motion_scenes.py <OUT_dir> --html-only # 렌더 없이 장면 html 만 생성(Studio 확인용)
"""

from __future__ import annotations

import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402
import card_templates  # noqa: E402  (revid 스타일 카드 6종)
import card_templates_clean  # noqa: E402  (theme "clean": 화이트+파랑 고급 스타일, 2026-10-23)

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILL_DIR = HERE.parent
TEMPLATE = SKILL_DIR / "hyperframes"
MIN_DUR = 2.5  # 모션이 읽히려면 최소 이 정도는 필요


# ---------------------------------------------------------------- 환경 찾기
def plugin_cli() -> list[str]:
    """설치된 HyperFrames 플러그인 런처(최신 버전). 없으면 npx."""
    pat = str(Path.home() / ".claude" / "plugins" / "cache" / "hyperframes" / "hyperframes"
              / "*" / "skills" / "hyperframes" / "scripts" / "plugin-cli.mjs")
    found = glob.glob(pat)
    if found:
        def ver(p):
            m = re.search(r"hyperframes[\\/](\d+)\.(\d+)\.(\d+)[\\/]", p)
            return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)
        return ["node", max(found, key=ver)]
    return ["npx", "--yes", "hyperframes"]


def _headless_shells() -> list[str]:
    return glob.glob(str(SKILL_DIR / "remotion" / "node_modules" / ".remotion" / "chrome-headless-shell"
                         / "**" / "chrome-headless-shell.exe"), recursive=True)


def browser_path() -> str | None:
    """렌더용 브라우저 = **Remotion 전용 headless-shell 만**(V2.3, 사용자 지시 2026-10-25).
    평소 쓰는 크롬(C:\\Program Files\\Google\\Chrome\\...\\chrome.exe)으로는 절대 넘어가지 않는다 —
    hyperframes preflight 가 `chrome.exe --version` 을 실행하면 Windows 에서 진짜 크롬 창(프로필 선택)이 뜬다.
    스킬 remotion 폴더에 headless-shell 이 없으면 `npx remotion browser ensure` 로 한 번 받아 본다."""
    env = os.environ.get("HYPERFRAMES_BROWSER_PATH")
    if env and Path(env).is_file() and "headless" in Path(env).name.lower():
        return env
    cands = _headless_shells()
    if not cands and (SKILL_DIR / "remotion" / "node_modules").is_dir():
        print("[브라우저] 전용 렌더 브라우저(headless-shell)가 없어 받는 중: npx remotion browser ensure")
        subprocess.run("npx remotion browser ensure", cwd=str(SKILL_DIR / "remotion"), shell=True)
        cands = _headless_shells()
    return cands[0] if cands else None


def render_env() -> dict:
    env = dict(os.environ)
    ff = toolpaths.ffmpeg()
    if ff:
        env["PATH"] = str(Path(ff).parent) + os.pathsep + env.get("PATH", "")
    b = browser_path()
    if b:
        env["HYPERFRAMES_BROWSER_PATH"] = b
    return env


def ffprobe_dur(p: Path) -> float:
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- 화면 생성
# 모션그래픽을 올려 둘 '오버레이 패널'의 화면 여백(px): [left, top, right, bottom].
# 패널은 화면 일부만 차지하고, 나머지엔 실사 푸티지가 그대로 보인다(= 전체화면 모션 금지).
# bottom 여백은 Remotion 하단 자막(약 25%) 자리를 비우려고 크게 둔다.
DEFAULT_BOX = [260, 120, 260, 300]
# 블록은 전체화면용이라 아래 ~25%(자막 자리)를 비워 둔다. 패널 안에서는 그 빈칸이 낭비이므로
# 블록의 위쪽 CONTENT_H 만 패널에 맞춰 넣는다(아래는 #overlay 의 overflow:hidden 으로 잘림).
# 블록 글자는 모두 y < 약 790 에 있으므로 864 면 안전 → 같은 패널에서 글자가 약 20% 커진다.
CONTENT_H = 864


def _overlay_geom(box):
    """패널 사각형과, 1920xCONTENT_H 블록 영역을 그 안에 맞춰 넣는 scale/offset 을 계산."""
    L, T, R, B = [int(x) for x in box]
    W, H = 1920 - L - R, 1080 - T - B
    k = min(W / 1920.0, H / float(CONTENT_H))
    sw, sh = 1920 * k, CONTENT_H * k
    return L, T, W, H, round(k, 4), round((W - sw) / 2.0, 1), round((H - sh) / 2.0, 1)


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
      :root {
        --ground: #10221a; --fg: #f3f7f4; --brand: #ff9b2f; --accent: #ffd34d; --accent-2: #8fd3b6;
        --font-display: "Black Han Sans", sans-serif; --font-body: "Gothic A1", sans-serif;
      }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1920px; height: 1080px; overflow: hidden; background: #000; }
      #root { position: relative; width: 100%; height: 100%; font-family: var(--font-body); color: var(--fg); }
      /* 실사 푸티지를 전체화면으로 깔고(z0), 그 위에 모션그래픽을 '패널'로만 올린다 */
      #bg { position: absolute; inset: 0; z-index: 0;
        background: radial-gradient(ellipse at 50% 40%, #1f4434 0%, #10221a 55%, #07120d 100%); }
      #overlay { position: absolute; z-index: 5; overflow: hidden; border-radius: 30px;
        box-shadow: 0 30px 80px rgba(0,0,0,.45); }
      /* 패널 뒤 그늘 — 배경 실사가 글자 많은 화면이어도 읽히게 충분히 진하게. 패널 밖은 실사 그대로 */
      #scrim { position: absolute; inset: 0; z-index: 4; border-radius: 30px;
        background: linear-gradient(180deg, rgba(6,16,11,.72) 0%, rgba(6,16,11,.80) 100%);
        box-shadow: inset 0 0 0 2px rgba(143,211,182,.18); }
      /* 블록은 1920x1080 로 렌더한 뒤 패널 크기만큼 축소(transform). 내부 좌표계는 그대로라 안전 */
      #stage { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
        transform-origin: top left; z-index: 6; }
      #label { position: absolute; left: 0; right: 0; top: 150px; z-index: 7; text-align: center;
        font-weight: 900; font-size: 66px; letter-spacing: -1px; white-space: nowrap; color: var(--fg); }
      #sub { position: absolute; left: 0; right: 0; bottom: 300px; z-index: 7; text-align: center;
        font-weight: 700; font-size: 46px; color: #cfe3d8; white-space: nowrap; }
      .mount { position: absolute; inset: 0; z-index: 2; }
    </style>
  </head>
  <body>
"""


def _attr_json(obj) -> str:
    return html.escape(json.dumps(obj, ensure_ascii=False), quote=True)


# kind → (composition id, 블록 파일, vars 만들기). 블록은 모두 SKILL_DIR/hyperframes/compositions 에 있다.
def _counter(v):
    return {"start": float(v.get("start", 0)), "end": float(v["end"]),
            "decimals": int(v.get("decimals", 0)), "prefix": str(v.get("prefix", "")),
            "suffix": str(v.get("suffix", "")), "accent": "green", "glow": True}


def _headline(v):
    text = str(v["text"])
    idx = v.get("accent_word_index")
    if idx is None:
        idx = max(0, len(text.split()) - 1)
    return {"text": text, "accent_word_index": int(idx), "accent": "green", "shadow": True}


def _kinetic(v):
    return {"text": str(v["text"]), "color": "#f3f7f4", "font_size": int(v.get("font_size", 120))}


def _bars(v):
    return {"title": str(v.get("title", "")), "subtitle": str(v.get("subtitle", "")),
            "labels": list(v["labels"]), "values": [float(x) for x in v["values"]],
            "valueLabels": list(v.get("valueLabels", [])),
            "highlight": int(v.get("highlight", -1)), "source": str(v.get("source", ""))}


def _line(v):
    return {"title": str(v.get("title", "")), "subtitle": str(v.get("subtitle", "")),
            "labels": list(v["labels"]), "values": [float(x) for x in v["values"]],
            "valueLabels": list(v.get("valueLabels", [])), "source": str(v.get("source", ""))}


def _compare(v):
    return {k: str(v.get(k, "")) for k in
            ("title", "left_label", "left_value", "right_label", "right_value", "note")}


def _quote(v):
    return {"quote": str(v["quote"]), "speaker": str(v.get("speaker", "")), "role": str(v.get("role", ""))}


def _list(v):
    items = [str(x) for x in v["items"]][:4]
    if len(items) < 2:
        raise ValueError("list 는 items 2~4개")
    return {"title": str(v.get("title", "")), "items": items}


def _article(v):
    body = str(v["body"])
    hl = [str(h) for h in v.get("highlights", []) if str(h) and str(h) in body][:3]
    return {"outlet": str(v.get("outlet", "")), "date": str(v.get("date", "")),
            "headline": str(v.get("headline", "")), "body": body, "highlights": hl}


def _dots(v):
    return {"title": str(v.get("title", "")), "total": int(v.get("total", 100)), "filled": float(v["filled"]),
            "value": str(v.get("value", "")), "label": str(v.get("label", "")), "note": str(v.get("note", ""))}


def _chips(v):
    return {"line1": str(v["line1"]), "line2": str(v.get("line2", "")),
            "chips": [str(x) for x in v.get("chips", [])][:7]}


KINDS = {
    "counter":  ("count-up", "compositions/components/count-up.html", _counter),
    "headline": ("headline-slam", "compositions/components/headline-slam.html", _headline),
    "kinetic":  ("kinetic-center-build", "compositions/components/kinetic-center-build.html", _kinetic),
    "bars":     ("news-bars", "compositions/news-bars.html", _bars),
    "line":     ("news-line", "compositions/news-line.html", _line),
    "compare":  ("news-compare", "compositions/news-compare.html", _compare),
    "quote":    ("news-quote", "compositions/news-quote.html", _quote),
    "list":     ("news-list", "compositions/news-list.html", _list),
    # revid.ai 기법 블록(뉴스영상자동화ai 와 공용): 기사 원문 형광펜 / 점 100개 비율 / 고스트 문장 + 키워드 칩
    "article":  ("news-article", "compositions/news-article.html", _article),
    "dots":     ("news-dots", "compositions/news-dots.html", _dots),
    "chips":    ("news-chips", "compositions/news-chips.html", _chips),
}


def build_html(kind: str, v: dict, dur: float, bg_src: str | None = None,
               bg_start: float = 0.0, box=None) -> str:
    """씬 하나의 HyperFrames 루트 html. 실사 푸티지(bg_src)를 전체화면으로 깔고, 모션그래픽은
    1920x1080 으로 렌더한 뒤 패널 크기(box)에 맞춰 축소해 '위에 올린다'(전체화면 아님)."""
    if kind not in KINDS:
        raise ValueError("알 수 없는 motion kind: %s (%s)" % (kind, "/".join(KINDS)))
    comp_id, comp_src, make_vars = KINDS[kind]
    D = round(dur, 3)
    mount_start = 0.2
    mount_dur = round(max(0.5, D - mount_start), 3)
    L, T, W, H, k, ox, oy = _overlay_geom(box or DEFAULT_BOX)
    parts = [HEAD,
             f'    <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" '
             f'data-width="1920" data-height="1080">\n']
    # 배경: 실사 푸티지 전체화면(muted). 없으면 그라데이션 폴백.
    if bg_src:
        parts.append(f'      <video id="bgv" class="clip" src="{html.escape(bg_src)}" muted playsinline '
                     f'data-start="0" data-duration="{D}" data-media-start="{round(bg_start, 2)}" data-track-index="0" '
                     f'style="position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;z-index:0"></video>\n')
    else:
        parts.append(f'      <div id="bg" class="clip" data-start="0" data-duration="{D}" data-track-index="0"></div>\n')
    vd = make_vars(v)
    if kind in ("counter", "headline", "kinetic", "article", "dots", "chips"):
        # registry 블록은 퇴장·정지 타이밍을 root.dataset.duration 으로 계산하는데, 마운트되면 그 값이
        # 전달되지 않아 늘 기본값(2~3.5초)이 쓰였다 → 헤드라인이 3초쯤 화면 밖으로 빠져나감. 길이를 변수로 직접 준다.
        vd["dur"] = mount_dur
    # 오버레이 패널(화면 일부). scrim(그늘) + stage(블록을 축소해 담는 1920x1080 좌표계).
    parts.append(f'      <div id="overlay" style="left:{L}px;top:{T}px;width:{W}px;height:{H}px">\n')
    parts.append(f'        <div id="scrim" class="clip" data-start="0" data-duration="{D}" data-track-index="1"></div>\n')
    parts.append(f'        <div id="stage" style="transform:translate({ox}px,{oy}px) scale({k})">\n')
    tl = []
    if kind == "counter":
        # 라벨/부제는 clip 자체가 글자 요소(중첩 X). opacity·y 만 애니메이트(display/visibility 금지 규칙 준수)
        label = html.escape(str(v.get("label", "")))
        sub = html.escape(str(v.get("sub", "")))
        if label:
            parts.append(f'          <div id="label" class="clip" data-start="0" data-duration="{D}" '
                         f'data-track-index="3">{label}</div>\n')
            tl.append('tl.fromTo("#label", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 0.1);')
        if sub:
            parts.append(f'          <div id="sub" class="clip" data-start="0" data-duration="{D}" '
                         f'data-track-index="4">{sub}</div>\n')
            tl.append('tl.fromTo("#sub", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }, %s);'
                      % min(2.1, D * 0.6))
    parts.append(f'          <div id="m-{kind}" class="mount" data-composition-id="{comp_id}" '
                 f'data-composition-src="{comp_src}" data-start="{mount_start}" data-duration="{mount_dur}" '
                 f'data-track-index="2" data-track-kind="graphics" '
                 f'data-variable-values="{_attr_json(vd)}"></div>\n')
    parts.append('        </div>\n      </div>\n')   # /stage, /overlay
    parts.append("    </div>\n    <script>\n      const tl = gsap.timeline({ paused: true });\n")
    parts += ["      " + x + "\n" for x in tl]
    parts.append('      window.__timelines["main"] = tl;\n      tl.seek(0);\n    </script>\n  </body>\n</html>\n')
    return "".join(parts)


# ---------------------------------------------------------------- 실행
BLOCK_FILE = {k: v[1] for k, v in KINDS.items()}


def set_block_duration(proj: Path, kind: str, dur: float):
    """마운트 길이는 '블록 자체 길이'를 넘을 수 없다(넘으면 그 시점에 블록이 사라짐).
    count-up 3s / headline-slam 3.5s 처럼 짧게 고정돼 있으므로, 렌더 직전에 작업 폴더의
    블록 사본 길이를 이 씬 길이로 맞춘다(원본 템플릿은 그대로)."""
    f = proj / BLOCK_FILE[kind]
    s = f.read_text(encoding="utf-8")
    d = "%.3f" % dur
    s = re.sub(r'data-composition-duration="[\d.]+"', 'data-composition-duration="%s"' % d, s, count=1)
    # 템플릿 root 뿐 아니라 안쪽 무대 clip(count-up 의 .cu-stage 등)에도 고정 길이가 있다 → 전부 맞춘다
    s = re.sub(r'(?<![-\w])data-duration="[\d.]+"', 'data-duration="%s"' % d, s)
    f.write_text(s, encoding="utf-8")


def ensure_project(out_dir: Path) -> Path:
    """OUT/motion/ 에 템플릿 사본(블록·폰트 포함). 이미 있으면 재사용."""
    proj = out_dir / "motion"
    if not (proj / "hyperframes.json").is_file():
        shutil.copytree(TEMPLATE, proj, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("renders", "node_modules", ".hyperframes", "index.html"))
    # 예전에 만든 작업 사본엔 나중에 추가된 블록(article/dots/chips 등)이 없다 → 없는 블록만 채운다
    for _, rel, _ in KINDS.values():
        if not (proj / rel).is_file():
            (proj / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(TEMPLATE / rel, proj / rel)
    return proj


def _render(cli, proj: Path, env: dict, dst: Path, fmt: str = "mp4") -> bool:
    cmd = cli + ["render", str(proj), "-o", str(dst), "--quality", "looks", "--quiet"]
    if fmt != "mp4":
        cmd += ["--format", fmt]   # mov = ProRes 4444 + 알파(투명)
    r = subprocess.run(cmd, cwd=str(proj), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode == 0 and dst.is_file() and dst.stat().st_size > 0:
        return True
    tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
    print("fail %s  %s" % (dst.name, " | ".join(tail)[:400]))
    return False


def run(out_dir: Path, only=None, force=False, html_only=False, overlay=False, overlay_only_all=False):
    sp = out_dir / "scenes.json"
    data = json.loads(sp.read_text(encoding="utf-8"))
    proj = ensure_project(out_dir)
    cli = plugin_cli()
    env = render_env()
    if not html_only and not env.get("HYPERFRAMES_BROWSER_PATH"):
        sys.exit("[중단] 전용 렌더 브라우저(headless-shell)가 없습니다. 평소 쓰는 크롬은 쓰지 않습니다.\n"
                 "  해결: 스킬 폴더 remotion 에서 `npm install` 후 `npx remotion browser ensure` 를 실행하세요.")
    (out_dir / "media").mkdir(exist_ok=True)
    made = skipped = failed = 0
    for sc in data.get("scenes", []):
        m = sc.get("media") or {}
        if m.get("type") != "motion":
            continue
        sid = int(sc["id"])
        if only and sid not in only:
            continue
        dst = out_dir / "media" / ("%02d_motion.mp4" % sid)
        have = dst.is_file() and dst.stat().st_size > 0
        if have and not force:
            m["src"] = "media/%s" % dst.name
            m["motion"] = "none"   # 비워 두면 build_props 기본값(kenburns_in)으로 모션 장면이 확대된다
            if not overlay:
                skipped += 1
                continue
        overlay_only = overlay_only_all or (have and not force)   # 합성본은 있으면 다시 안 만듦
        a = out_dir / (sc.get("audio") or "")
        dur = ffprobe_dur(a) if sc.get("audio") and a.is_file() else float(sc.get("dur_sec", 5))
        dur = max(MIN_DUR, dur)
        # 실사 배경(선택): media.bg = OUT 기준 영상 경로(예: "footage/crowd.mp4"), media.bg_start = 시작 초.
        # HyperFrames 는 프로젝트 안의 assets/ 경로만 읽으므로 씬별로 복사해 둔다.
        bg_src = None
        if m.get("bg"):
            bsrc = out_dir / m["bg"]
            if bsrc.is_file():
                bdst = proj / "assets" / "bg" / ("%02d%s" % (sid, bsrc.suffix.lower()))
                bdst.parent.mkdir(parents=True, exist_ok=True)
                if not bdst.is_file() or bdst.stat().st_size != bsrc.stat().st_size:
                    # 하드링크(디스크 추가 사용 0) — 씬마다 실사를 복사하다 176씬에 14GB 가 쌓여 디스크가 가득 찼다(2026-10-24)
                    bdst.unlink(missing_ok=True)
                    try:
                        os.link(bsrc, bdst)
                    except OSError:
                        shutil.copy2(bsrc, bdst)
                bg_src = "assets/bg/%s" % bdst.name
                # 배경 클립 끝을 넘으면(TTS 가 길어졌을 때 흔함) 시작점을 당겨 자동 보정 — 배경이 먼저 끝나지 않게
                bdur = ffprobe_dur(bsrc)
                bs = float(m.get("bg_start", 0))
                if bdur > 0 and bs + dur > bdur - 0.1:
                    nb = round(max(0.0, bdur - dur - 0.1), 2)
                    if nb != bs:
                        print("  [자동보정] %02d 배경 시작 %.1f→%.1f초 (클립 %.1fs, 씬 %.1fs)%s"
                              % (sid, bs, nb, bdur, dur, "  ※ 클립이 씬보다 짧아 끝부분 정지" if dur > bdur else ""))
                        m["bg_start"] = nb
            else:
                print("  [warn] %02d 배경 영상 없음: %s → 그라데이션 배경으로" % (sid, m["bg"]))
        if not bg_src:
            print("  [주의] %02d 실사 배경(bg) 없음 — 모션그래픽은 푸티지 위에 올리는 게 기본이다."
                  " media.bg 에 footage 경로를 넣어 재렌더 권장" % sid)
        kind = m.get("kind", "")
        # scenes.json 최상위 "theme": "clean" → 화이트+파랑 템플릿(panel/full 레이아웃·chapter). 없으면 v2 노랑 그대로.
        T = card_templates_clean if data.get("theme") == "clean" else card_templates
        card = kind in T.CARD_KINDS
        side = m.get("side") or ("left" if sid % 2 else "right")   # 카드는 좌우 번갈아(실사 가림 분산)
        try:
            if card:   # revid 스타일 떠 있는 카드(기본)
                T.ensure_fonts(proj)
                extra = {"layout": m.get("layout", "panel")} if T is card_templates_clean else {}
                page = T.build(kind, m.get("vars") or {}, dur, bg_src=bg_src,
                               bg_start=float(m.get("bg_start", 0)), side=side, **extra)
            else:      # bars/line 등 registry 블록 → 패널 축소 방식
                page = build_html(kind, m.get("vars") or {}, dur, bg_src=bg_src,
                                  bg_start=float(m.get("bg_start", 0)), box=m.get("box"))
        except (KeyError, ValueError) as e:
            print("fail %02d  vars 오류: %s" % (sid, e))
            failed += 1
            continue
        # HyperFrames 프로젝트는 루트 html 이 index.html 하나여야 한다(여러 개면 multiple_root_compositions 오류).
        # 그래서 씬마다 index.html 을 바꿔 쓰고 렌더한다. 원본 데이터는 scenes.json 의 vars 에 남아 있어 언제든 재생성.
        (proj / "index.html").write_text(page, encoding="utf-8")
        if not card:
            set_block_duration(proj, kind, round(max(0.5, dur - 0.2), 3))  # 마운트 길이와 동일
        if html_only:
            print("html %02d  index.html (%.1fs)  ← 마지막 html-only 씬만 남음" % (sid, dur))
            continue
        if not overlay_only:
            if _render(cli, proj, env, dst):
                m["src"] = "media/%s" % dst.name
                m["motion"] = "none"   # 모션그래픽 위에 Remotion 줌을 겹치지 않는다
                print("ok   %02d  %-8s %.1fs  %s" % (sid, kind, dur, side if card else ""))
                made += 1
            else:
                failed += 1
        # CapCut 용: 같은 카드를 배경 실사 없이 투명(MOV ProRes 4444)으로 — 실사 위 별도 레이어
        if overlay and card:
            odst = out_dir / "media" / ("%02d_overlay.mov" % sid)
            if odst.is_file() and odst.stat().st_size > 0 and not force:
                m["overlay"] = "media/%s" % odst.name
            else:
                (proj / "index.html").write_text(
                    T.build(kind, m.get("vars") or {}, dur, side=side, transparent=True,
                            **({"layout": m.get("layout", "panel")} if T is card_templates_clean else {})), encoding="utf-8")
                if _render(cli, proj, env, odst, fmt="mov"):
                    m["overlay"] = "media/%s" % odst.name
                    print("ok   %02d  overlay(투명) %.1fs" % (sid, dur))
                else:
                    failed += 1
        sc["media"] = m
        if bg_src and not html_only:   # 렌더가 끝난 씬의 배경 사본(링크)은 지운다 — 원본은 OUT/footage 에 있다
            (proj / bg_src).unlink(missing_ok=True)
    sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n== 모션그래픽: 렌더 %d / 건너뜀 %d / 실패 %d ==  (프로젝트: %s)" % (made, skipped, failed, proj))
    if failed:
        print("실패 씬은 vars 를 고치거나 `npx hyperframes check` 로 원인을 보고 --only N --force 로 재시도.")
    report_ratio(out_dir, data)


def report_ratio(out_dir: Path, data: dict):
    """실제 TTS 길이 기준으로 모션그래픽 비율을 재서 목표(scenes.json motionRatio)와 비교한다."""
    total = motion = 0.0
    kinds = {}
    for sc in data.get("scenes", []):
        a = out_dir / (sc.get("audio") or "")
        d = ffprobe_dur(a) if sc.get("audio") and a.is_file() else float(sc.get("dur_sec", 0) or 0)
        total += d
        m = sc.get("media") or {}
        if m.get("type") == "motion":
            motion += max(MIN_DUR, d)
            kinds[m.get("kind")] = kinds.get(m.get("kind"), 0) + 1
    if total <= 0:
        return
    ratio = motion / total
    target = data.get("motionRatio")
    print("모션그래픽 비율: %.0f%%  (%.0f초 / 전체 %.0f초)  종류별: %s"
          % (ratio * 100, motion, total, ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    if target is not None:
        gap = (ratio - float(target)) * 100
        print("목표 %.0f%% 대비 %+.0f%%p%s" % (float(target) * 100, gap,
              "  → 씬 배정을 조정할 것" if abs(gap) > 10 else "  (허용 범위)"))


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--only", default=None, help="쉼표구분 씬 id")
    ap.add_argument("--force", action="store_true", help="이미 있어도 다시 렌더")
    ap.add_argument("--html-only", action="store_true", help="렌더 없이 장면 html 만 생성")
    ap.add_argument("--overlay", action="store_true",
                    help="CapCut 용 투명 오버레이(media/NN_overlay.mov)도 만든다(카드 6종)")
    ap.add_argument("--overlay-only", action="store_true", help="합성본은 건너뛰고 투명 오버레이만")
    a = ap.parse_args()
    only = set(int(x) for x in a.only.split(",")) if a.only else None
    run(Path(a.out_dir), only, a.force, a.html_only, overlay=a.overlay or a.overlay_only,
        overlay_only_all=a.overlay_only)


if __name__ == "__main__":
    _main()
