# -*- coding: utf-8 -*-
"""공식 광고 영상(전 세계 국가별 버전) 찾기 — 사용자 지시 2026-10-31.
브랜드는 같은 차의 광고(TV CM·론칭 필름·디자인 필름·워크어라운드)를 나라마다 다른 공식 채널에 올린다
(예: Volkswagen / Volkswagen News / VW UK / VW Deutschland / VW Brasil / VW México / VW España / VW France /
 VW Italia / VW Nederland / VW Australia / VW South Africa / VW Japan / VW China ...). 같은 광고도 나라마다
편집·자막·컷 길이가 달라서, 한 편만 쓰면 반복이 되지만 국가 버전을 여러 개 받으면 '다른 소스'로 고르게 쓸 수 있다.

하는 일
 1) 나라별 언어로 '광고' 검색어를 만들어 유튜브 검색(yt-dlp, 다운로드 안 함)
 2) 채널 이름에 브랜드가 들어간 결과만 남김(= 공식·딜러 공식 채널) — 한국 채널(Korea/코리아/한국어 제목)은 제외
 3) 제목에 모델 키워드가 있는 것만 남기고, 길이 10초~10분(광고·필름 길이)만
 4) --channel 로 받은 공식 채널 핸들의 /videos 목록도 훑어 같은 기준으로 추가
결과: OUT/_search/official_ads.txt  (id|초|채널|제목)  +  dl.py 용 목록 OUT/_search/dl_official.txt (id off)

사용
  python official_ads.py "OUT" --brand Volkswagen --model "ID. Tiguan" --must tiguan
  python official_ads.py "OUT" --brand Hyundai --model "IONIQ 9" --must ioniq --channel @Hyundai --channel @HyundaiUSA --channel @HyundaiUK
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

# 나라별 '광고' 단어(제목·검색어) — 영어·독일어·프랑스어·스페인어·포르투갈어·이탈리아어·네덜란드어·일본어·중국어·폴란드어·튀르키예어
AD_WORDS = ["commercial", "TV spot", "official film", "launch film", "design film", "official video", "walkaround official",
            "Werbung", "Werbespot", "publicité", "anuncio", "comercial", "propaganda", "pubblicità", "spot TV",
            "reclame", "CM", "広告", "テレビCM", "广告片", "官方视频", "reklama", "reklam filmi"]
KO = re.compile(r"[가-힣]|korea|코리아", re.I)


def ytsearch(q, n):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", "--js-runtimes", "node", "ytsearch%d:%s" % (n, q)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


def channel_list(handle, n):
    url = "https://www.youtube.com/%s/videos" % handle.lstrip("/")
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", "--playlist-end", str(n), url],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = []
    for l in r.stdout.splitlines():
        if l.startswith("{"):
            d = json.loads(l); d.setdefault("channel", handle); out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--brand", required=True, help="브랜드(채널 이름 필터), 예: Volkswagen")
    ap.add_argument("--model", required=True, help="모델명(검색어), 예: 'ID. Tiguan'")
    ap.add_argument("--must", required=True, help="제목에 꼭 있어야 할 단어(쉼표로 여러 개, 하나만 맞으면 통과), 예: tiguan")
    ap.add_argument("--alias", default="", help="브랜드 다른 표기(쉼표), 예: VW,Volkswagen News")
    ap.add_argument("--channel", action="append", default=[], help="공식 채널 핸들(@Volkswagen 등) — 여러 번")
    ap.add_argument("--per", type=int, default=12, help="검색어당 결과 수")
    ap.add_argument("--min-sec", type=int, default=10)
    ap.add_argument("--max-sec", type=int, default=600)
    a = ap.parse_args()
    out = Path(a.out_dir).resolve(); (out / "_search").mkdir(parents=True, exist_ok=True)
    brands = [a.brand] + [x.strip() for x in a.alias.split(",") if x.strip()]
    bre = re.compile("|".join(re.escape(b) for b in brands), re.I)
    must = [m.strip().lower() for m in a.must.split(",") if m.strip()]
    qs = ["%s %s %s" % (a.brand, a.model, w) for w in AD_WORDS]
    rows = {}
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda q: ytsearch(q, a.per), qs)) + list(ex.map(lambda h: channel_list(h, 300), a.channel))
    for lst in res:
        for d in lst:
            vid, ch, ti = d.get("id"), (d.get("channel") or d.get("uploader") or ""), (d.get("title") or "")
            du = int(d.get("duration") or 0)
            if not vid or vid in rows:
                continue
            if not bre.search(ch) or KO.search(ch) or KO.search(ti):
                continue
            if must and not any(m in ti.lower() for m in must):
                continue
            if du and not (a.min_sec <= du <= a.max_sec):
                continue
            rows[vid] = (du, ch, ti)
    lines = ["%s|%d|%s|%s" % (k, v[0], v[1], v[2]) for k, v in sorted(rows.items(), key=lambda x: x[1][1])]
    (out / "_search" / "official_ads.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "_search" / "dl_official.txt").write_text("\n".join("%s off" % k for k in rows) + "\n", encoding="utf-8")
    chs = sorted({v[1] for v in rows.values()})
    print("공식 광고 후보 %d편 / 채널 %d개: %s" % (len(rows), len(chs), ", ".join(chs)))
    for l in lines:
        print(" ", l)
    print("→ 눈으로 제목 확인 후 _search/dl_official.txt 에서 안 맞는 줄을 지우고 dl.py 로 받는다")


if __name__ == "__main__":
    main()
