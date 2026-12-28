# -*- coding: utf-8 -*-
"""나라별 BYD 공식 광고 검색·다운로드 (2026-12-20 사용자 지시:
"애매한 소스 영상들은 BYD 공식 광고 영상들 각 나라마다 언어로 검색해서 다운받아서 사용").
- 나라마다 그 나라 말로 검색 → 채널 이름에 BYD/比亚迪 가 들어간 '공식 채널' + 15~240초 광고만.
- 파일 이름: source/bydad__<id>.mp4   (bydad = BYD 공식 광고, 배정 때 주제 브랜드 소스로 취급)
python byd_ads_find.py --list   후보만 보기 / python byd_ads_find.py [N]  N편까지 받기(기본 120)
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
SRC = (OUT / "source").resolve()
BRAND = re.compile(r"byd|比亚迪|比亞迪|비와이디", re.I)
BAD = re.compile(r"review|test drive|walkaround|walk around|vs\b|comparison|unboxing|reaction|podcast|interview|news|launch event|live|press conference|"
                 r"리뷰|시승|비교|후기|試乗|レビュー|reseña|prueba|teste|avaliação|test\b|recensione|essai|รีวิว|ทดลองขับ|ulasan|測評|评测|试驾", re.I)
Q = {
    "kr": ["BYD 광고", "BYD 아토3 광고", "BYD 씰 광고", "BYD 씨라이언7 광고", "BYD 코리아 TVC"],
    "jp": ["BYD CM", "BYD ATTO 3 CM", "BYD DOLPHIN CM", "BYD SEAL CM", "BYD SEALION 7 CM"],
    "cn": ["比亚迪 广告片", "比亚迪 宣传片", "比亚迪 汉 广告", "比亚迪 海豹 广告", "比亚迪 宋 广告"],
    "en": ["BYD official commercial", "BYD TVC", "BYD Atto 3 commercial", "BYD Seal commercial", "BYD Dolphin commercial", "BYD Sealion 7 TVC", "BYD Shark 6 commercial"],
    "uk_au": ["BYD UK advert", "BYD Australia TVC", "BYD New Zealand ad"],
    "es": ["BYD anuncio", "BYD comercial México", "BYD comercial Chile", "BYD Colombia comercial"],
    "pt": ["BYD comercial Brasil", "BYD propaganda", "BYD Dolphin Mini comercial"],
    "de": ["BYD Werbung", "BYD Werbespot", "BYD TV Spot Deutschland"],
    "fr": ["BYD publicité", "BYD spot pub"],
    "it": ["BYD spot", "BYD pubblicità"],
    "nl_nordic": ["BYD reclame", "BYD reklame", "BYD reklamfilm"],
    "tr": ["BYD reklam", "BYD reklam filmi"],
    "th": ["BYD โฆษณา", "BYD ATTO 3 โฆษณา"],
    "id_my": ["BYD iklan", "BYD iklan TV", "BYD Malaysia TVC"],
    "vn_ph": ["BYD quảng cáo", "BYD Philippines TVC"],
    "ar_il": ["BYD إعلان", "BYD פרסומת"],
    "in": ["BYD India TVC", "BYD eMAX 7 TVC"],
}


def ys(q):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", "ytsearch30:" + q],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


have = {p.stem.split("__", 1)[1] for p in SRC.glob("*.mp4")}
ban = set(json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))["ban"])


def cands(k):
    out = {}
    for q in Q[k]:
        for e in ys(q):
            t = e.get("title") or ""; c = e.get("channel") or e.get("uploader") or ""; d = e.get("duration") or 0
            if not BRAND.search(c):            # 공식(브랜드) 채널만
                continue
            if not (15 <= d <= 240) or BAD.search(t) or e["id"] in have:
                continue
            out.setdefault(e["id"], {"id": e["id"], "t": t, "c": c, "d": d, "k": k})
    return list(out.values())


with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(cands, Q))
allc = {}
for xs in res:
    for x in xs:
        allc.setdefault(x["id"], x)
# 나라 고르게 섞기
by = {}
for x in allc.values():
    by.setdefault(x["k"], []).append(x)
for v in by.values():
    v.sort(key=lambda x: (not (20 <= x["d"] <= 120), x["d"]))
order = []
while any(by.values()):
    for k in list(by):
        if by[k]:
            order.append(by[k].pop(0))
(OUT / "_search/byd_ads_cands.json").write_text(json.dumps(order, ensure_ascii=False, indent=1), encoding="utf-8")
N = int(next((a for a in sys.argv[1:] if a.isdigit()), 120))
if "--list" in sys.argv:
    print("후보", len(order))
    for x in order[:N]:
        print(x["k"], x["id"], x["d"], x["c"][:18].encode("cp949", "replace").decode("cp949"), "|", x["t"][:50].encode("cp949", "replace").decode("cp949"))
    sys.exit()


def dl(x):
    dst = SRC / ("bydad__%s.mp4" % x["id"])
    if dst.is_file() or x["id"] in ban:
        return
    subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]", "--remux-video", "mp4",
                    "-o", str(dst.with_suffix(".%(ext)s")), "https://www.youtube.com/watch?v=" + x["id"]], capture_output=True)
    print(x["k"], x["id"], "OK" if dst.is_file() else "실패", flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(dl, order[:N]))
print("BYD 광고", len(list(SRC.glob("bydad__*.mp4"))))
