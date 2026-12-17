#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키워드(영어) → 영상 플랫폼 검색 → 소스 영상 5~11개 다운로드(롱폼+숏폼 모두).

국뽕영상ai자동화 전용 소스 수급기. Claude 가 한국어 키워드를 영어로 번역해
영어 쿼리를 넘기면, yt-dlp 로 **우선순위대로** 영상을 찾아 받는다:

  1순위 YouTube   → 2순위 TikTok → 3순위 Instagram → 4순위 Facebook

- 롱폼·숏폼 둘 다 받는다(쇼츠 제외하지 않음). 너무 긴 것만 --max-sec(기본 2400초=40분)로 제한.
- 목표 개수 5~11개. 앞 순위에서 모자라면 다음 순위 플랫폼으로 채운다.
- 해상도 1080p 이하. 소리는 받되 이후 prepare_footage 가 무음 처리.
- 저장: OUT/source/<platform>_<id>.mp4, 목록 OUT/source/downloaded.json.

유의: YouTube 는 키워드 검색(ytsearch)이 바로 되지만, TikTok/Instagram/Facebook 은
해시태그 페이지로 접근하며 **로그인 쿠키가 필요할 때가 많다**. 그 플랫폼까지 내려가면
`--cookies-from-browser firefox` 을 붙여 재시도한다(파이어폭스에 로그인돼 있어야 함).

CLI:
  python source_videos.py <OUT_dir> --query "korea street food foreigner reaction" --count 8
  python source_videos.py <OUT_dir> --query "..." --count 6 --cookies-from-browser firefox
  python source_videos.py <OUT_dir> --query "..." --only youtube     # 유튜브만
  python source_videos.py <OUT_dir> --query "..." --url https://youtu.be/XXXX   # 타겟 영상 먼저 포함
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        # 로그 파일로 리다이렉트해도 진행 상황이 바로 보이게 줄 단위 flush
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

PRIORITY = ["youtube", "bilibili", "niconico", "tiktok", "instagram", "facebook"]  # 2026-10-25: 해외 플랫폼 확대(빌리빌리·니코니코)
VID_EXT = (".mp4", ".mkv", ".webm", ".mov", ".m4v")
# 원본 소리는 어차피 버리므로(prepare_footage 가 무음 변환) 영상 트랙만 받는다 → 용량↓, merge 불필요.
# 코덱은 따지지 않는다(어차피 prepare_footage 가 H.264 로 다시 인코딩). VP9/AV1 이 같은 화질에 더 작고,
# 특정 포맷이 유튜브에서 속도 제한(초당 수 KB)에 걸리는 경우도 있어 avc1 고집은 오히려 손해였다.
# 영상 트랙만 → 없으면(틱톡 등) 합쳐진 포맷.
FORMAT = "bv*[height<=1080]/b[height<=1080]/b"


def _ffmpeg_args() -> list[str]:
    """이 PC 는 ffmpeg 가 PATH 에 없다 → yt-dlp 에 위치를 직접 알려야 merge/변환이 된다."""
    ff = toolpaths.ffmpeg()
    return ["--ffmpeg-location", str(Path(ff).parent)] if ff else []


def _has_video(path: Path) -> bool:
    """음성 전용 스트림(.f251.webm 등)을 영상으로 오인하지 않도록 실제 영상 트랙이 있는지 본다."""
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return "video" in r.stdout


def _existing_video(src_dir: Path, stem: str) -> Path | None:
    """이미 받은 파일 재사용. merge 실패로 남은 스트림(.f137.mp4 등)이면 영상 트랙 파일을 골라
    <stem>.<ext> 로 이름을 정리한다. .part(받다 만 파일)는 쓰지 않는다."""
    cands = [f for f in src_dir.glob(stem + ".*")
             if f.suffix.lower() in VID_EXT and f.stat().st_size > 0 and _has_video(f)]
    if not cands:
        return None
    best = max(cands, key=lambda f: f.stat().st_size)
    canon = src_dir / (stem + best.suffix.lower())
    if best != canon:
        if canon.exists():
            canon.unlink()
        best.rename(canon)
    # 같은 stem 의 남은 찌꺼기(음성 스트림·.part·.ytdl) 정리
    for f in src_dir.glob(stem + ".*"):
        if f != canon:
            f.unlink(missing_ok=True)
    return canon


def _tag(query: str) -> str:
    """해시태그/태그 페이지용: 영문/숫자만 남겨 소문자로 이어 붙인다."""
    return "".join(ch for ch in query.lower() if ch.isalnum())


def _search_target(platform: str, query: str, pool: int) -> str:
    """플랫폼별 검색/태그 진입 URL(또는 ytsearch 지시자)."""
    tag = _tag(query)
    if platform == "youtube":
        return "ytsearch%d:%s" % (pool, query)
    if platform == "bilibili":       # 중국 — yt-dlp 내장 검색(중국어 검색어 권장)
        return "bilisearch%d:%s" % (pool, query)
    if platform == "niconico":       # 일본 — yt-dlp 내장 검색(일본어 검색어 권장)
        return "nicosearch%d:%s" % (pool, query)
    if platform == "tiktok":
        return "https://www.tiktok.com/tag/%s" % tag
    if platform == "instagram":
        return "https://www.instagram.com/explore/tags/%s/" % tag
    if platform == "facebook":
        return "https://www.facebook.com/hashtag/%s" % tag
    raise ValueError("unknown platform %s" % platform)


def _candidates(yt, platform, query, pool, max_sec, cookies):
    """플랫폼에서 후보 목록(메타데이터)을 뽑는다. 실패하면 빈 리스트."""
    target = _search_target(platform, query, pool)
    cmd = yt + ["--dump-json", "--skip-download", "--ignore-errors",
                "--playlist-end", str(pool),
                "--match-filter", "duration <= %d" % max_sec]
    if cookies:
        cmd += ["--cookies-from-browser", cookies]
    cmd.append(target)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    items = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        vid = j.get("id")
        url = j.get("webpage_url") or j.get("url")
        if not vid or not url:
            continue
        items.append({
            "platform": platform, "id": str(vid),
            "title": j.get("title") or "",
            "duration": int(j.get("duration") or 0),
            "url": url,
        })
    if not items and r.returncode != 0:
        tail = r.stderr.strip().splitlines()[-2:]
        print("   (%s 후보 없음: %s)" % (platform, " | ".join(tail)[:160]))
    return items


def _download(yt, cand, src_dir, cookies):
    stem = "%s_%s" % (cand["platform"], cand["id"])
    have = _existing_video(src_dir, stem)
    if have:
        print("      (이미 있음 — 재사용)")
        return have
    tmpl = str(src_dir / (stem + ".%(ext)s"))
    cmd = yt + _ffmpeg_args() + ["-f", FORMAT, "--no-playlist", "--ignore-errors",
                                 "-o", tmpl, cand["url"]]
    if cookies:
        cmd += ["--cookies-from-browser", cookies]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    got = _existing_video(src_dir, stem)
    if not got:
        tail = (r.stderr or r.stdout).strip().splitlines()[-2:]
        print("      (%s)" % " | ".join(tail)[:200])
    return got


def _platform_of(url: str) -> str:
    u = url.lower()
    for p in ("bilibili", "niconico", "tiktok", "instagram", "facebook"):
        if p in u or (p == "facebook" and "fb.watch" in u):
            return p
    return "youtube"


def _url_candidate(yt, url, cookies):
    """사용자가 직접 지정한 링크(타겟 영상 등)의 메타데이터."""
    cmd = yt + ["--dump-json", "--skip-download", "--no-playlist", url]
    if cookies:
        cmd += ["--cookies-from-browser", cookies]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in r.stdout.splitlines():
        if line.strip().startswith("{"):
            try:
                j = json.loads(line)
            except json.JSONDecodeError:
                continue
            return {"platform": _platform_of(url), "id": str(j.get("id")),
                    "title": j.get("title") or "", "duration": int(j.get("duration") or 0),
                    "url": j.get("webpage_url") or url, "pinned": True}
    print("   (링크 정보 못 읽음: %s)" % url)
    return None


def _relevant(c, must) -> bool:
    """제목에 must 단어가 하나라도 있어야 받는다(검색 상위라도 주제와 무관한 영상 걸러내기)."""
    if not must:
        return True
    t = (c.get("title") or "").lower()
    return any(m in t for m in must)


def run(out_dir: Path, query: str, count: int, max_sec: int,
        only: str | None, cookies: str | None, urls=None, must=None, list_only=False):
    yt = toolpaths.ytdlp()
    if not yt:
        raise SystemExit("yt-dlp 없음 — pip install yt-dlp")
    count = max(10, count)                              # 최소 10개(사용자 지시 2026-10-23: 10~20개, 더 필요하면 20개 넘게)
    src_dir = out_dir / "source"
    src_dir.mkdir(parents=True, exist_ok=True)
    platforms = [only] if only else PRIORITY
    pool = max(20, count * 3)

    # 이어 받기: 이전 실행의 목록을 유지하고 그 위에 추가한다(다른 검색어로 재실행해 장면을 보충할 때).
    # count 는 '전체' 목표 개수(최소 10, 보통 12~20). 파일이 지워진 항목은 버린다.
    done, seen = [], set()
    mpath = src_dir / "downloaded.json"
    if mpath.is_file():
        try:
            prev = json.loads(mpath.read_text(encoding="utf-8")).get("videos", [])
        except ValueError:
            prev = []
        for c in prev:
            if c.get("file") and Path(c["file"]).is_file():
                done.append(c)
                seen.add((c["platform"], c["id"]))
        if done:
            print("[이어 받기] 기존 %d개 유지 → 전체 목표 %d개" % (len(done), count))
    queries = sorted(set([c.get("query") for c in done if c.get("query")] + [query]))

    def save():
        # 받을 때마다 저장 → 중간에 끊겨도 받은 목록이 남는다(이어 받기의 근거)
        manifest = {"query": query, "queries": queries, "max_sec": max_sec, "count": len(done),
                    "priority": platforms, "videos": done}
        mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    def take(c, ck):
        key = (c["platform"], c["id"])
        if key in seen:
            return
        d = c["duration"]
        kind = "숏폼" if 0 < d <= 60 else "롱폼"
        if not c.get("pinned") and not _relevant(c, must):
            print("   [제외] %s  (%d:%02d)  %s  ← 제목에 %s 없음" % (c["id"], d // 60, d % 60, c["title"][:50], "/".join(must)))
            return
        seen.add(key)
        if list_only:
            print("   [후보] %s %s  (%d:%02d %s)  %s" % (c["platform"], c["id"], d // 60, d % 60, kind, c["title"][:70]))
            return
        print("   [받기] %s %s  (%d:%02d %s)  %s"
              % (c["platform"], c["id"], d // 60, d % 60, kind, c["title"][:50]))
        f = _download(yt, c, src_dir, ck)
        if f:
            c["file"] = str(f); c["bytes"] = f.stat().st_size
            c["form"] = "short" if 0 < d <= 60 else "long"
            done.append(c)
            save()
            print("      -> %s (%.1f MB)" % (f.name, c["bytes"] / 1e6))
        else:
            print("      실패 — 건너뜀")

    # 0) 사용자가 직접 준 링크(타겟 영상)를 먼저 받는다 — 개수에 포함.
    for u in urls or []:
        ck = cookies if cookies else (None if _platform_of(u) == "youtube" else "chrome")
        print("[지정 링크] %s" % u)
        c = _url_candidate(yt, u, ck)
        if c:
            take(c, ck)

    for platform in platforms:
        if len(done) >= count:
            break
        # 비(非)유튜브는 로그인 쿠키가 필요할 때가 많다 → 지정 없으면 chrome 로 시도.
        ck = cookies if cookies else (None if platform == "youtube" else "chrome")
        print("[%s] 검색: \"%s\"%s" % (platform, query, "  (cookies=%s)" % ck if ck else ""))
        cands = _candidates(yt, platform, query, pool, max_sec, ck)
        print("   후보 %d개" % len(cands))
        for c in cands:
            if len(done) >= count:
                break
            c["query"] = query
            take(c, ck)

    if list_only:
        print("\n(--list: 후보만 출력, 다운로드 안 함. 고른 영상은 --url 로 받는다)")
        return
    save()

    print("\n완료: 소스 영상 %d개 → %s" % (len(done), src_dir))
    print("목록: source/downloaded.json")
    by = {}
    for c in done:
        by[c["platform"]] = by.get(c["platform"], 0) + 1
    print("플랫폼별: %s" % ("  ".join("%s %d" % kv for kv in by.items()) or "없음"))
    for c in done:
        print("  %-9s %s  %d:%02d  %s" % (c["platform"], c["id"],
              c["duration"] // 60, c["duration"] % 60, c["title"][:60]))
    if len(done) < 5:
        print("\n[경고] 5개 미만 — 키워드(영어)를 더 일반적으로 바꾸거나,"
              " TikTok/IG/FB 는 파이어폭스 로그인 후 --cookies-from-browser firefox 로 재시도.")


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--query", required=True, help="영어로 번역한 검색 키워드")
    ap.add_argument("--count", type=int, default=14, help="목표 개수(최소 10, 보통 12~20 — 필요하면 그 이상)")
    ap.add_argument("--max-sec", type=int, default=2400, help="최대 길이(초). 숏폼 제한 없음")
    ap.add_argument("--only", choices=PRIORITY, default=None, help="한 플랫폼만")
    ap.add_argument("--cookies-from-browser", dest="cookies", default=None,
                    help="예: chrome (TikTok/IG/FB 로그인 세션 사용)")
    ap.add_argument("--url", action="append", default=[],
                    help="꼭 넣을 영상 링크(타겟 영상 등). 여러 번 지정 가능. 먼저 받고 개수에 포함")
    ap.add_argument("--must", default="",
                    help="쉼표구분. 제목에 이 중 하나라도 있어야 받음(예: korea,korean,gukbap)")
    ap.add_argument("--list", dest="list_only", action="store_true",
                    help="다운로드 없이 후보만 출력(Claude 가 보고 --url 로 골라 받기)")
    a = ap.parse_args()
    must = [m.strip().lower() for m in a.must.split(",") if m.strip()]
    run(Path(a.out_dir), a.query, a.count, a.max_sec, a.only, a.cookies, a.url, must, a.list_only)


if __name__ == "__main__":
    _main()
