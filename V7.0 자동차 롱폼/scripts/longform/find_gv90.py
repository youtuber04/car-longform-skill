# -*- coding: utf-8 -*-
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parents[1]; SRC = OUT / "source"
HANGUL = re.compile(r"[가-힣]")
BAD = re.compile(r"reaction|podcast|#shorts|render|rendering|leak|spy|news|AI generated|imagin|predict|price in india|vs\b", re.I)
Q = ["Genesis GV90 review", "Genesis GV90 first look", "GV90 Neolun walkaround", "Genesis GV90 interior tour", "Genesis GV90 coach doors",
     "Genesis GV90 4K", "2027 Genesis GV90", "Genesis GV90 POV", "Genesis GV90 Test", "Genesis GV90 essai", "Genesis GV90 обзор",
     "Genesis GV90 prueba", "ジェネシス GV90", "捷尼赛思 GV90", "Genesis GV90 Monterey Car Week", "Genesis GV90 reveal event", "GV90 Neolun Pebble Beach",
     "Genesis GV90 drive", "Genesis GV90 detailed look", "Genesis Neolun production"]
have = {p.stem.split("__", 1)[1] for p in SRC.glob("*.mp4")}
def ys(q):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", "ytsearch25:" + q], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]
out = {}
with ThreadPoolExecutor(5) as ex:
    for res in ex.map(ys, Q):
        for e in res:
            t = e.get("title") or ""; c = e.get("channel") or e.get("uploader") or ""; d = e.get("duration") or 0
            if HANGUL.search(c + t) or not (20 <= d <= 1500) or BAD.search(t) or e["id"] in have:
                continue
            if not re.search(r"gv ?90|neolun", t, re.I):
                continue
            out.setdefault(e["id"], {"id": e["id"], "t": t, "c": c, "d": d})
xs = sorted(out.values(), key=lambda x: (not (40 <= x["d"] <= 700), x["d"]))
per = {}; pick = []
for x in xs:
    if per.get(x["c"], 0) >= 2: continue
    per[x["c"]] = per.get(x["c"], 0) + 1; pick.append(x)
for x in pick: print(x["id"], "|", x["d"], "|", x["c"][:24], "|", x["t"][:70])
json.dump(pick, open(OUT / "_search/gv90_more.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
