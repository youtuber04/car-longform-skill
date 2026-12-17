# -*- coding: utf-8 -*-
"""크리에이티브 커먼즈 필터(유튜브 sp=EgIwAQ) 검색 → 주제별 후보 → 1080p 다운로드 (사용자 지시 2026-11-12: CC 영상 최우선)
python _search/cc_find.py [--list]   --list 면 후보만 _search/cc_cands.json 에 저장
"""
import json, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parents[1]; SRC = OUT / "source"; SRC.mkdir(exist_ok=True)
HANGUL = re.compile(r"[가-힣]")
BAD = re.compile(r"reaction|unboxing|podcast|news live|interview|tips|how to|vs\.? ?quiz|compilation of fails|#shorts|accident|wreck|funny", re.I)
# 주제: (검색어들, 제목에 하나는 있어야 하는 말, 받을 개수)
X = {
 "gv90": (["genesis gv90", "genesis gv90 review", "genesis gv90 walkaround", "2027 genesis gv90", "genesis gv90 exterior"], ["gv90", "gv 90", "neolun"], 12),
 "neolun": (["gv90 neolun", "genesis neolun", "genesis gv90 coach door", "neolun concept"], ["neolun", "coach", "gv90"], 10),
 "neolun_int": (["genesis gv90 interior", "gv90 neolun interior", "genesis neolun interior seat"], ["interior", "inside", "seat", "neolun", "gv90"], 6),
 "magma": (["genesis gv60 magma", "gv60 magma", "genesis magma"], ["magma"], 9),
 "maybach": (["mercedes maybach eqs suv", "maybach eqs 680", "mercedes maybach suv"], ["maybach"], 6),
 "tesla_fsd": (["tesla fsd v14", "tesla full self driving", "tesla fsd supervised city"], ["fsd", "self driving", "self-driving", "autopilot"], 6),
 "model_x": (["tesla model x 2025", "tesla model x plaid"], ["model x"], 3),
 "byd": (["byd god's eye", "byd seal 2025", "byd 天神之眼", "byd sealion 7"], ["byd", "god", "天神"], 4),
 "china_ev": (["zeekr 9x", "xiaomi yu7", "chinese ev autonomous driving"], ["zeekr", "xiaomi", "yu7", "chinese", "china"], 3),
 "crash": (["car side impact crash test", "suv crash test side", "crash test dummy side impact"], ["crash", "impact", "test"], 5),
 "genesis_other": (["genesis g90 2026", "genesis gv80 2026", "genesis g90"], ["genesis", "g90", "gv80"], 5),
 "lexus_lm": (["lexus lm 500h", "lexus lm"], ["lm"], 3),
 "i7": (["bmw i7 m70", "bmw i7"], ["i7"], 3),
 "g580": (["mercedes g580", "mercedes g class electric"], ["g580", "g 580", "g-class", "eq"], 3),
 "escalade": (["cadillac escalade iq"], ["escalade"], 2),
 "robotaxi": (["waymo robotaxi", "waymo driverless"], ["waymo", "robotaxi"], 3),
}


def ys(q):
    u = "https://www.youtube.com/results?search_query=%s&sp=EgIwAQ%%253D%%253D" % urllib.parse.quote(q)
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", "40", "-j", u],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


have = {p.stem.split("__", 1)[1] for p in SRC.glob("*.mp4")}
ban = set(json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))["ban"]) if (OUT / "_search/ban.json").is_file() else set()


def cands(k):
    qs, must, n = X[k]; out = {}
    for q in qs:
        for e in ys(q):
            t = e.get("title") or ""; c = e.get("channel") or e.get("uploader") or ""; d = e.get("duration") or 0
            tl = t.lower()
            if HANGUL.search(c) or (HANGUL.search(t) and not re.search(r"[a-zA-Z]{4}", t)):
                continue
            if not (15 <= d <= 1500) or BAD.search(t) or not any(m in tl for m in must) or e["id"] in have:
                continue
            out.setdefault(e["id"], {"id": e["id"], "t": t, "c": c, "d": d})
    # 짧은 시네마틱(30~300초) 먼저, 같은 채널은 2편까지
    xs = sorted(out.values(), key=lambda x: (not (30 <= x["d"] <= 300), x["d"]))
    pick, per = [], {}
    for x in xs:
        if per.get(x["c"], 0) >= 2:
            continue
        per[x["c"]] = per.get(x["c"], 0) + 1; pick.append(x)
        if len(pick) >= n:
            break
    return k, pick, list(out.values())


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(cands, X))
(OUT / "_search/cc_cands.json").write_text(json.dumps({k: a for k, _, a in res}, ensure_ascii=False, indent=1), encoding="utf-8")
if "--list" in sys.argv:
    for k, p, a in res:
        print("==", k, "후보", len(a), "선택", len(p))
        for x in p:
            print("   ", x["id"], x["d"], x["c"][:20], "|", x["t"][:60])
    sys.exit()


def dl(item):
    k, x = item
    dst = SRC / ("%s__%s.mp4" % (k, x["id"]))
    if dst.is_file():
        return
    subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]", "--remux-video", "mp4",
                    "-o", str(dst.with_suffix(".%(ext)s")), "https://www.youtube.com/watch?v=" + x["id"]], capture_output=True)
    print(k, x["id"], "OK" if dst.is_file() else "실패", x["t"][:50].encode("cp949", "replace").decode("cp949"), flush=True)


jobs = [(k, x) for k, p, _ in res for x in p if x["id"] not in ban]
with ThreadPoolExecutor(4) as ex:
    list(ex.map(dl, jobs))
print("받은 소스", len(list(SRC.glob("*.mp4"))))
