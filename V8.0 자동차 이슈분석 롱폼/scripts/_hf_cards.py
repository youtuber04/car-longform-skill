# -*- coding: utf-8 -*-
"""칼럼 원문 카드(흰 종이 + 검은 글씨 + 노란 형광펜) · 반박 카드(HyperFrames 모션) → footage/sNNN.mp4 덮어쓰기.
2026-12-29 사용자 지시: 칼럼 반박 장면엔 드론·서류 화면 대신 칼럼 원문을 흰 바탕 검은 글씨로 띄우고 핵심을 노란 하이라이트,
반박은 HyperFrames 모션으로.  _hf_cards.json = [{type: col|reb|stat|list, scenes:[연속 장면], ...}]
카드 하나 = 장면 여러 개(span): footage 길이 합만큼 한 번 렌더 → 장면별로 잘라 덮어씀(애니메이션이 끊기지 않게).
build render 뒤 · assemble 전에 실행.  python _hf_cards.py OUT [--only 0,3] [--test]"""
import glob, html, json, os, re, shutil, subprocess, sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
ONLY = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")} if "--only" in sys.argv else None
TEST = "--test" in sys.argv
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe"); FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
FD = Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/fonts_pretendard"
PROJ = OUT / "_hf"
COL_SRC = "이슈인팩트 · [김필수의 오토컬처] · 2026.12.26"
COL_TITLE = "유럽에서 승인한 테슬라 FSD, 우리가 열기에는 시간이 필요하다"


def dur_of(p):
    r = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


def cli():
    pat = str(Path.home() / ".claude/plugins/cache/hyperframes/hyperframes/*/skills/hyperframes/scripts/plugin-cli.mjs")
    f = sorted(glob.glob(pat))
    return ["node", f[-1]] if f else ["npx", "--yes", "hyperframes"]


def env():
    e = dict(os.environ)
    e["PATH"] = str(Path(FF).parent) + os.pathsep + e.get("PATH", "")
    e["HYPERFRAMES_BROWSER_PATH"] = str(Path.home() / ".claude/skills/뉴스영상자동화ai/remotion/node_modules/.remotion/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe")
    return e


E = lambda s: html.escape(str(s), quote=True)

HEAD = """<!doctype html><html lang="ko"><head><meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
@font-face { font-family: "Pre"; font-weight: 500; src: url("assets/fonts/Pretendard-Medium.otf"); }
@font-face { font-family: "Pre"; font-weight: 700; src: url("assets/fonts/Pretendard-Bold.otf"); }
@font-face { font-family: "Pre"; font-weight: 800; src: url("assets/fonts/Pretendard-ExtraBold.otf"); }
@font-face { font-family: "Pre"; font-weight: 900; src: url("assets/fonts/Pretendard-Black.otf"); }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1920px; height: 1080px; overflow: hidden; }
#root { position: relative; width: 1920px; height: 1080px; font-family: "Pre", sans-serif; word-break: keep-all; }
/* ── 칼럼 원문 카드: 아래 260px 은 영상 자막 자리 ── */
.col-bg { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 30%, #f4f5f7 0%, #dfe3e9 100%); }
.grid { position: absolute; inset: 0; background-size: 80px 80px; background-position: 0px 0px; }
.grid.lt { background-image: linear-gradient(rgba(60,80,120,.16) 2px, transparent 2px), linear-gradient(90deg, rgba(60,80,120,.16) 2px, transparent 2px); }
.grid.dk { background-image: linear-gradient(rgba(140,190,255,.16) 2px, transparent 2px), linear-gradient(90deg, rgba(140,190,255,.16) 2px, transparent 2px); }
.colwrap { position: absolute; left: 0; right: 0; top: 0; height: 820px; display: flex; align-items: center; justify-content: center; }
.paper { position: relative; width: 1500px; min-height: 420px; background: #fff; border-radius: 10px;
  box-shadow: 0 30px 80px rgba(20,30,60,.18), 0 2px 0 rgba(0,0,0,.04); padding: 54px 84px; transform-origin: 50% 40%; }
.paper .src { display: flex; align-items: center; gap: 18px; font-weight: 700; font-size: 26px; color: #6b7280; }
.paper .tag { background: #d7262e; color: #fff; padding: 6px 16px; border-radius: 6px; font-weight: 800; font-size: 24px; }
.paper .ttl { margin-top: 22px; font-weight: 900; font-size: 40px; color: #111; letter-spacing: -0.5px; line-height: 1.3; }
.paper .rule { margin: 26px 0 30px; height: 2px; background: #e5e7eb; }
.paper .body { font-weight: 700; font-size: 50px; line-height: 1.62; color: #111; letter-spacing: -0.5px; }
.paper .body p + p { margin-top: 22px; }
.hl { background-image: linear-gradient(transparent 52%, #ffe14d 52%, #ffe14d 92%, transparent 92%);
  background-repeat: no-repeat; background-size: 0% 100%; padding: 0 2px; }
/* ── 반박 카드 ── */
.reb-bg { position: absolute; inset: -60px; background: radial-gradient(ellipse at 30% 20%, #1d3a7a 0%, #0c1a3d 55%, #060d22 100%); }
.glow { position: absolute; width: 900px; height: 900px; border-radius: 50%; background: radial-gradient(circle, rgba(64,140,255,.35), transparent 65%); left: 1100px; top: -200px; }
.kick { position: absolute; left: 0; right: 0; top: 96px; text-align: center; }
.kick span { display: inline-block; background: #2f7bff; color: #fff; font-weight: 900; font-size: 34px; padding: 10px 30px; border-radius: 40px; letter-spacing: 1px; }
.strike { position: absolute; left: 0; right: 0; top: 210px; text-align: center; font-weight: 800; font-size: 64px; color: #9fb0cf; }
.strike .w { position: relative; display: inline-block; }
.strike .line { position: absolute; left: -10px; right: -10px; top: 52%; height: 8px; background: #ff3b3b; border-radius: 4px; transform-origin: 0 50%; transform: scaleX(0); }
.strike .x { display: inline-block; margin-right: 22px; color: #ff4d4d; font-weight: 900; }
.arrow { position: absolute; left: 0; right: 0; top: 318px; text-align: center; font-size: 60px; color: #5fa0ff; font-weight: 900; }
.big { position: absolute; left: 80px; right: 80px; top: 400px; text-align: center; font-weight: 900; font-size: 116px; line-height: 1.15; color: #fff; letter-spacing: -2px; }
.big em { font-style: normal; color: #ffe14d; }
.detail { position: absolute; left: 120px; right: 120px; top: 640px; text-align: center; font-weight: 700; font-size: 42px; color: #bcd3ff; line-height: 1.5; }
.num { position: absolute; left: 0; right: 0; top: 260px; text-align: center; font-weight: 900; font-size: 220px; color: #fff; letter-spacing: -6px; }
.num small { font-size: 110px; color: #ffe14d; margin-left: 10px; letter-spacing: -2px; }
.nlabel { position: absolute; left: 0; right: 0; top: 560px; text-align: center; font-weight: 800; font-size: 50px; color: #fff; }
.nsub { position: absolute; left: 0; right: 0; top: 640px; text-align: center; font-weight: 700; font-size: 38px; color: #bcd3ff; }
.rows { position: absolute; left: 200px; right: 200px; top: 210px; }
.row { display: flex; align-items: center; height: 118px; border-bottom: 2px solid rgba(255,255,255,.12); font-size: 54px; }
.row .c { flex: 1; color: #9fb0cf; font-weight: 700; position: relative; }
.row .c i { position: absolute; left: -6px; top: 50%; height: 6px; width: 0; background: #ff3b3b; border-radius: 3px; }
.row .f { flex: 1.15; color: #fff; font-weight: 900; text-align: right; }
.row .f b { color: #ffe14d; }
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="%(D)s" data-width="1920" data-height="1080">
<div id="all" class="clip" data-start="0" data-duration="%(D)s" data-track-index="0" style="position:absolute;inset:0">
"""
TAIL = """</div></div>
<script>
const tl = gsap.timeline({ paused: true });
%(JS)s
window.__timelines["main"] = tl;
tl.seek(0);
</script></body></html>
"""


def hl_text(txt, his):
    s = E(txt)
    for i, h in enumerate(his):
        s = s.replace(E(h), '<span class="hl" id="h%d">%s</span>' % (i, E(h)), 1)
    return s


def page_col(c, D):
    paras = c["quote"] if isinstance(c["quote"], list) else [c["quote"]]
    his = c.get("hi", [])
    his = his if isinstance(his, list) else [his]
    body = "".join("<p>%s</p>" % hl_text(p, his) for p in paras)
    h = ('<div class="col-bg"></div><div class="grid lt" id="grid"></div><div class="colwrap"><div class="paper" id="paper"><div class="src"><span class="tag">칼럼 원문</span>%s</div>'
         '<div class="ttl">%s</div><div class="rule"></div><div class="body" id="body">%s</div></div></div>') % (E(COL_SRC), E(COL_TITLE), body)
    js = ['tl.fromTo("#paper", {y: 40, opacity: 0}, {y: 0, opacity: 1, duration: 0.5, ease: "power3.out"}, 0);',
          'tl.fromTo("#body p", {opacity: 0, y: 14}, {opacity: 1, y: 0, duration: 0.45, stagger: 0.25, ease: "power2.out"}, 0.25);',
          'tl.fromTo("#paper", {scale: 1.0, x: -40}, {scale: 1.07, x: 40, duration: %.2f, ease: "none"}, 0);' % D,
          'tl.fromTo("#grid", {backgroundPosition: "0px 0px"}, {backgroundPosition: "%.0fpx %.0fpx", duration: %.2f, ease: "none"}, 0);' % (-36 * D, -24 * D, D)]
    t = 0.9
    for i in range(len(his)):
        js.append('tl.to("#h%d", {backgroundSize: "100%% 100%%", duration: 0.7, ease: "power2.inOut"}, %.2f);' % (i, t))
        t += 0.8
    return h, "\n".join(js)


def page_reb(c, D):
    h = '<div class="reb-bg" id="bg"></div><div class="grid dk" id="grid"></div><div class="glow" id="glow"></div>'
    h += '<div class="kick" id="kick"><span>%s</span></div>' % E(c.get("kicker", "팩트체크"))
    h += '<div class="strike" id="st"><span class="x">✕</span><span class="w">%s<span class="line" id="ln"></span></span></div>' % E(c["strike"])
    h += '<div class="arrow" id="ar">▼</div>'
    h += '<div class="big" id="big">%s</div>' % c["big"]   # <em> 허용
    if c.get("detail"):
        h += '<div class="detail" id="dt">%s</div>' % E(c["detail"])
    js = ['tl.fromTo("#bg", {scale: 1.0, x: 0}, {scale: 1.08, x: -30, duration: %.2f, ease: "none"}, 0);' % D,
          'tl.fromTo("#glow", {x: 0, y: 0}, {x: -260, y: 120, duration: %.2f, ease: "sine.inOut"}, 0);' % D,
          'tl.fromTo("#grid", {backgroundPosition: "0px 0px"}, {backgroundPosition: "%.0fpx %.0fpx", duration: %.2f, ease: "none"}, 0);' % (-36 * D, -24 * D, D),
          'tl.fromTo("#kick", {y: -30, opacity: 0}, {y: 0, opacity: 1, duration: 0.4, ease: "back.out(2)"}, 0.05);',
          'tl.fromTo("#st", {opacity: 0, y: 20}, {opacity: 1, y: 0, duration: 0.4}, 0.25);',
          'tl.to("#ln", {scaleX: 1, duration: 0.45, ease: "power2.inOut"}, 0.8);',
          'tl.fromTo("#ar", {opacity: 0, y: -15}, {opacity: 1, y: 0, duration: 0.3}, 1.2);',
          'tl.fromTo("#big", {opacity: 0, scale: 0.85}, {opacity: 1, scale: 1, duration: 0.55, ease: "back.out(1.8)"}, 1.4);']
    if c.get("detail"):
        js.append('tl.fromTo("#dt", {opacity: 0, y: 16}, {opacity: 1, y: 0, duration: 0.45}, 2.0);')
    return h, "\n".join(js)


def page_stat(c, D):
    h = '<div class="reb-bg" id="bg"></div><div class="grid dk" id="grid"></div><div class="glow" id="glow"></div>'
    h += '<div class="kick" id="kick"><span>%s</span></div>' % E(c.get("kicker", "팩트체크"))
    h += '<div class="num" id="num"><span id="nv">0</span><small>%s</small></div>' % E(c["unit"])
    h += '<div class="nlabel" id="nl">%s</div><div class="nsub" id="ns">%s</div>' % (E(c["label"]), E(c.get("sub", "")))
    v = c["value"]
    js = ['tl.fromTo("#bg", {scale: 1.0, x: 0}, {scale: 1.08, x: -30, duration: %.2f, ease: "none"}, 0);' % D,
          'tl.fromTo("#glow", {x: 0, y: 0}, {x: -260, y: 120, duration: %.2f, ease: "sine.inOut"}, 0);' % D,
          'tl.fromTo("#grid", {backgroundPosition: "0px 0px"}, {backgroundPosition: "%.0fpx %.0fpx", duration: %.2f, ease: "none"}, 0);' % (-36 * D, -24 * D, D),
          'tl.fromTo("#kick", {y: -30, opacity: 0}, {y: 0, opacity: 1, duration: 0.4, ease: "back.out(2)"}, 0.05);',
          'tl.fromTo("#num", {opacity: 0, scale: 0.9}, {opacity: 1, scale: 1, duration: 0.4}, 0.2);',
          'const o = {v: 0}; tl.to(o, {v: %s, duration: 1.4, ease: "power2.out", onUpdate: () => { document.getElementById("nv").textContent = Math.round(o.v).toLocaleString("ko-KR"); }}, 0.3);' % v,
          'tl.fromTo("#nl", {opacity: 0, y: 16}, {opacity: 1, y: 0, duration: 0.4}, 1.3);',
          'tl.fromTo("#ns", {opacity: 0, y: 16}, {opacity: 1, y: 0, duration: 0.4}, 1.7);']
    return h, "\n".join(js)


def page_list(c, D, starts):
    h = '<div class="reb-bg" id="bg"></div><div class="grid dk" id="grid"></div><div class="glow" id="glow"></div>'
    h += '<div class="kick" id="kick"><span>%s</span></div><div class="rows">' % E(c.get("kicker", "팩트체크 정리"))
    for i, (cl, f) in enumerate(c["items"]):
        h += '<div class="row" id="r%d"><div class="c">%s<i id="k%d"></i></div><div class="f">%s</div></div>' % (i, E(cl), i, f)
    h += '</div>'
    js = ['tl.fromTo("#bg", {scale: 1.0, x: 0}, {scale: 1.08, x: -30, duration: %.2f, ease: "none"}, 0);' % D,
          'tl.fromTo("#glow", {x: 0, y: 0}, {x: -260, y: 120, duration: %.2f, ease: "sine.inOut"}, 0);' % D,
          'tl.fromTo("#grid", {backgroundPosition: "0px 0px"}, {backgroundPosition: "%.0fpx %.0fpx", duration: %.2f, ease: "none"}, 0);' % (-36 * D, -24 * D, D),
          'tl.fromTo("#kick", {y: -30, opacity: 0}, {y: 0, opacity: 1, duration: 0.4, ease: "back.out(2)"}, 0.05);',
          'tl.set(".row", {opacity: 0.18}, 0);']
    for i in range(len(c["items"])):
        t = starts[min(i, len(starts) - 1)] + 0.15
        js.append('tl.to("#r%d", {opacity: 1, duration: 0.35}, %.2f);' % (i, t))
        js.append('tl.to("#k%d", {width: "60%%", duration: 0.4, ease: "power2.inOut"}, %.2f);' % (i, t + 0.35))
    return h, "\n".join(js)


def main():
    cards = json.loads((OUT / "_hf_cards.json").read_text(encoding="utf-8"))
    (PROJ / "assets/fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Medium", "Bold", "ExtraBold", "Black"):
        dst = PROJ / "assets/fonts" / ("Pretendard-%s.otf" % f)
        if not dst.is_file():
            shutil.copy2(FD / ("Pretendard-%s.otf" % f), dst)
    if not (PROJ / "hyperframes.json").is_file():
        tpl = Path.home() / ".claude/skills/뉴스영상자동화ai/hyperframes"
        for n in ("hyperframes.json", "meta.json", "package.json"):
            if (tpl / n).is_file():
                shutil.copy2(tpl / n, PROJ / n)
    (PROJ / "renders").mkdir(exist_ok=True)
    for k, c in enumerate(cards):
        if ONLY is not None and k not in ONLY:
            continue
        files = [OUT / "footage" / ("s%03d.mp4" % s) for s in c["scenes"]]
        durs = [dur_of(f) for f in files]
        D = round(sum(durs), 3)
        starts = [round(sum(durs[:i]), 3) for i in range(len(durs))]
        fn = {"col": page_col, "reb": page_reb, "stat": page_stat}.get(c["type"])
        h, js = page_list(c, D, starts) if c["type"] == "list" else fn(c, D)
        (PROJ / "index.html").write_text(HEAD.replace("%(D)s", str(D)) + h + TAIL.replace("%(JS)s", js), encoding="utf-8")
        mp4 = PROJ / "renders" / ("card_%02d.mp4" % k)
        r = subprocess.run(cli() + ["render", str(PROJ), "-o", str(mp4), "--quality", "looks", "--quiet"],
                           cwd=str(PROJ), env=env(), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or not mp4.is_file():
            print("실패 카드", k, (r.stdout + r.stderr)[-600:]); continue
        if TEST:
            print("시험 렌더", mp4, D); continue
        for f, a, d in zip(files, starts, durs):
            tmp = f.with_suffix(".hf.mp4")
            subprocess.run([FF, "-v", "error", "-y", "-ss", "%.3f" % a, "-i", str(mp4), "-t", "%.3f" % d, "-an", "-r", "30",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)], check=True)
            tmp.replace(f)
        print("카드 %02d %s 장면 %s %.1f초" % (k, c["type"], c["scenes"], D))


main()
