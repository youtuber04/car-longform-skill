# -*- coding: utf-8 -*-
"""배터리 구독제 주제용 추가 CC 소스 → source_extra (충전·배터리·돈·공장). python _dl_extra.py [--list]"""
import json, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parent; SRC = OUT / "source_extra"; SRC.mkdir(exist_ok=True)
HANGUL = re.compile(r"[가-힣]")
BAD = re.compile(r"unboxing|podcast|news live|interview|tutorial|how to|compilation|#shorts|fails|reaction|review|vlog", re.I)
X = {
 "evdrive": (["electric car driving pov 4k","ev driving highway cinematic","tesla model y driving pov","tesla model 3 driving road","ev car driving countryside b roll","electric car highway driving"], ["electric","ev","car","tesla","model"], 8),
 "teslacar": (["tesla model y exterior b roll","tesla model 3 driving cinematic","tesla car driving city","tesla model y white red"], ["tesla","model"], 6),
 "hyundaicar": (["hyundai ioniq 5 driving","genesis g80 driving b roll","hyundai sonata driving","genesis gv70 cinematic","hyundai ioniq 6 road"], ["hyundai","genesis","ioniq","sonata","g80","gv70"], 6),
 "seoulcity": (["seoul city traffic 4k","seoul street cars b roll","seoul road driving","korea highway traffic drone"], ["seoul","korea"], 4),
}


def ys(q):
    u = "https://www.youtube.com/results?search_query=%s&sp=EgIwAQ%%253D%%253D" % urllib.parse.quote(q)
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", "40", "-j", u],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


def cands(k):
    qs, must, n = X[k]; out = {}
    for q in qs:
        for e in ys(q):
            t = e.get("title") or ""; c = e.get("channel") or e.get("uploader") or ""; d = e.get("duration") or 0
            tl = t.lower()
            if HANGUL.search(c) or HANGUL.search(t):
                continue
            if not (10 <= d <= 1200) or BAD.search(t) or not any(m in tl for m in must):
                continue
            out.setdefault(e["id"], {"id": e["id"], "t": t, "c": c, "d": d})
    xs = sorted(out.values(), key=lambda x: (not (10 <= x["d"] <= 200), x["d"]))
    pick, per = [], {}
    for x in xs:
        if per.get(x["c"], 0) >= 2:
            continue
        per[x["c"]] = per.get(x["c"], 0) + 1; pick.append(x)
        if len(pick) >= n:
            break
    return k, pick


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(cands, X))
if "--list" in sys.argv:
    for k, p in res:
        print("==", k, "선택", len(p))
        for x in p:
            print("   ", x["id"], x["d"], x["c"][:20], "|", x["t"][:55])
    sys.exit()


def dl(item):
    k, x = item
    dst = SRC / ("%s__%s.mp4" % (k, x["id"]))
    if dst.is_file():
        return
    subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]", "--remux-video", "mp4",
                    "--cookies-from-browser", "firefox",
                    "-o", str(dst.with_suffix(".%(ext)s")), "https://www.youtube.com/watch?v=" + x["id"]], capture_output=True)
    print(k, x["id"], "OK" if dst.is_file() else "실패", flush=True)


jobs = [(k, x) for k, p in res for x in p]
with ThreadPoolExecutor(4) as ex:
    list(ex.map(dl, jobs))
print("source_extra 소스", len(list(SRC.glob("*.mp4"))))
