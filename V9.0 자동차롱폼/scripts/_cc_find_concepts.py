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
 "phonenav": (["phone navigation car mount", "google maps driving phone mount", "smartphone gps navigation car"], ["phone", "navigation", "gps", "maps", "mount"], 4),
 "sms": (["smartphone text message notification", "receiving text message phone"], ["message", "text", "sms", "notification"], 3),
 "taxi": (["seoul taxi", "korea taxi", "taxi city traffic"], ["taxi"], 4),
 "carnav": (["car navigation screen map", "in car gps navigation display", "byd navigation map"], ["navigation", "gps", "map"], 4),
 "manual": (["car owners manual", "owner's manual car book"], ["manual"], 2),
 "tailgate": (["byd tailgate", "power tailgate open", "kick sensor tailgate trunk"], ["tailgate", "trunk", "boot"], 3),
 "money": (["korean won banknotes", "counting money cash", "korean won money"], ["won", "money", "cash", "banknote"], 3),
 "showroom": (["byd showroom", "byd dealership", "electric car showroom"], ["showroom", "dealer", "store"], 3),
 "usedcar": (["used car lot", "used car dealership lot"], ["used", "lot"], 2),
 "highway": (["korea highway traffic", "expressway traffic korea", "highway traffic jam"], ["highway", "traffic", "expressway"], 3),
 "touchkey": (["touchscreen typing car", "car touch screen keyboard"], ["touch", "keyboard", "screen"], 2),
 "seatbelt": (["seat belt warning light", "fasten seat belt car"], ["seat belt", "seatbelt"], 2),
 "bodyshop": (["auto body paint shop", "car body repair painting"], ["paint", "body", "repair"], 3),
 "port": (["car carrier ship port", "byd car carrier ship"], ["carrier", "ship", "port"], 2),
 "letter": (["typing on laptop keyboard", "hands typing keyboard"], ["typing", "keyboard"], 2),
 "cluster": (["car digital instrument cluster", "car dashboard display"], ["cluster", "dashboard", "instrument"], 2),
 "update": (["car software update screen", "ota update car screen"], ["update", "ota"], 3),
 "rentcar": (["rental car lot", "car rental parking"], ["rental"], 2),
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
(OUT / "_search/cc_cands3.json").write_text(json.dumps({k: a for k, _, a in res}, ensure_ascii=False, indent=1), encoding="utf-8")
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
