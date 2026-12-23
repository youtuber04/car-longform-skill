#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""완성 영상 → 내 유튜브 채널 업로드 (YouTube Data API v3).

OUT/설명.txt 의 [제목]/[설명]/[태그](30개)/[해시태그] 를 메타데이터로 쓰고, 최종 mp4 를 올린다.
**기본은 일부 공개(unlisted)** — 사용자 지시(2026-10-22). 공개로 바꾸는 건 사용자가 스튜디오에서.

최초 1회 준비(사용자가 직접 — INSTALL.md 참고):
  1) Google Cloud 프로젝트에서 YouTube Data API v3 사용 설정
  2) OAuth 클라이언트(데스크톱 앱) 만들고 JSON 을 SKILL_DIR/youtube/client_secret.json 으로 저장
  3) 처음 실행하면 브라우저가 열리고 사용자가 자기 채널 계정으로 허용 → SKILL_DIR/youtube/token.json 저장
     (토큰·클라이언트 비밀값은 채팅에 출력하지 않는다)
  pip install google-api-python-client google-auth-oauthlib

CLI:
  python youtube_upload.py <OUT_dir> --dry-run                 # 올릴 내용만 출력(API 호출 없음)
  python youtube_upload.py <OUT_dir>                           # 일부 공개 업로드(기본)
  python youtube_upload.py <OUT_dir> --privacy private         # 비공개
  python youtube_upload.py <OUT_dir> --publish-at 2026-10-24T18:00:00+09:00   # 예약 공개(비공개로 올려 두고 그 시각 공개)
  python youtube_upload.py <OUT_dir> --thumbnail thumb.jpg
결과: OUT/youtube_upload.json (video id, 주소, 공개 범위)

주의: 검수(audit) 받지 않은 API 프로젝트로 올린 영상은 유튜브가 일부 공개를 요청해도 비공개로 고정한다
      → 스튜디오에서 일부 공개로 바꾸거나, Google 에 API 검수를 신청하면 요청한 공개 범위가 그대로 적용된다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

import os

SKILL_DIR = Path(__file__).resolve().parent.parent
# 팡피디 V2.0 정보·뉴스 / V2.0 국뽕 / V3.0 쿠팡 세 스킬이 같은 OAuth 클라이언트·채널 토큰·채널 목록을 쓴다(채널은 한 번만 등록).
YT_DIR = Path(os.environ.get("PANGPD_YT_DIR") or (Path.home() / ".claude" / "youtube_oauth"))
CLIENT_SECRET = YT_DIR / "client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def token_path(channel: str | None) -> Path:
    """채널마다 토큰을 따로 둔다(client_secret 하나로 여러 채널). --channel 없으면 token.json."""
    if not channel:
        return YT_DIR / "token.json"
    safe = re.sub(r"[^\w\-가-힣]", "_", channel)
    return YT_DIR / ("token_%s.json" % safe)
RENDER_OUT = SKILL_DIR / "remotion" / "out" / "news.mp4"


def parse_desc(path: Path) -> dict:
    """설명.txt → {title, description, tags}. 섹션: [제목] [설명] [태그] [해시태그].
    [태그] = 쉼표로 구분한 검색용 태그(최대 30개, 합계 500자 이내). 없으면 해시태그를 태그로 쓴다.
    [해시태그] = 설명 끝에 붙는 #태그(15개 넘으면 유튜브가 전부 무시하므로 10개 안팎)."""
    txt = path.read_text(encoding="utf-8")
    sec, cur = {}, None
    for line in txt.splitlines():
        m = re.match(r"^\[(.+?)\]\s*$", line.strip())
        if m:
            cur = m.group(1)
            sec[cur] = []
            continue
        if cur:
            sec[cur].append(line)
    # 첫 줄만 제목으로 — 메모장의 "(대안)" 줄까지 붙어 올라간 사고(2026-11-14 유로NCAP 영상)
    title = next((l.strip() for l in sec.get("제목", []) if l.strip() and not l.strip().startswith("(대안)")), "")
    desc = "\n".join(sec.get("설명", [])).strip()
    for extra in ("타임라인",):   # 챕터만 설명에 넣는다. [출처]·소스 링크는 설명에 넣지 않는다(사용자 지시 2026-10-29)
        body = "\n".join(sec.get(extra, [])).strip()
        if body:
            desc += "\n\n[%s]\n%s" % (extra, body)
    hash_raw = " ".join(sec.get("해시태그", [])).strip()
    # [해시태그] 는 "#a #b" 또는 "a, b, c"(# 없이 쉼표) 둘 다 받는다
    if "," in hash_raw:
        hash_words = [t.strip().lstrip("#") for t in hash_raw.split(",") if t.strip()]
    else:
        hash_words = [t.lstrip("#") for t in hash_raw.split() if t.strip()]
    tag_txt = " ".join(sec.get("태그", []))
    tags = [t.strip().lstrip("#") for t in tag_txt.split(",") if t.strip()]
    if not tags:
        tags = hash_words
    tags = list(dict.fromkeys(tags))[:30]
    if hash_words:   # 설명 끝 해시태그는 10개만(15개 넘으면 유튜브가 전부 무시)
        desc = (desc + "\n\n" + " ".join("#" + w.replace(" ", "") for w in hash_words[:10])).strip()
    if not title:
        raise SystemExit("설명.txt 에 [제목] 이 없습니다.")
    return limit_meta(title, desc, tags)


def limit_meta(title: str, desc: str, tags: list) -> dict:
    # 유튜브 제한: 제목 100자, 설명 5000바이트, 태그 합계 500자(공백 든 태그는 따옴표 2자 추가로 계산됨)
    if len(title) > 100:
        title = title[:99] + "…"
    while len(desc.encode("utf-8")) > 4900:
        desc = desc[:-200]
    out_tags, total = [], 0
    for t in tags:
        cost = len(t) + (2 if " " in t else 0) + 1
        if total + cost > 495:
            break
        out_tags.append(t)
        total += cost
    return {"title": title, "description": desc, "tags": out_tags}


def find_video(out: Path, given: str | None) -> Path:
    if given:
        return Path(given)
    c = [p for p in out.glob("*.mp4") if p.stat().st_size > 0]
    if c:
        return max(c, key=lambda p: p.stat().st_size)
    if RENDER_OUT.is_file():
        return RENDER_OUT
    raise SystemExit("올릴 mp4 를 찾지 못했습니다(OUT 폴더의 최종 mp4 또는 remotion/out/news.mp4). --video 로 지정하세요.")


def credentials(channel: str | None = None):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise SystemExit("필요 패키지: pip install google-api-python-client google-auth-oauthlib")
    TOKEN = token_path(channel)
    creds = None
    if TOKEN.is_file():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not CLIENT_SECRET.is_file():
            raise SystemExit("OAuth 클라이언트 파일이 없습니다: %s\n→ INSTALL.md 의 '유튜브 업로드 준비' 를 먼저 하세요." % CLIENT_SECRET)
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
        print("브라우저에서 업로드할 채널 계정으로 로그인해 '허용'을 누르세요…")
        creds = flow.run_local_server(port=0, prompt="consent")
    YT_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds


def upload(video: Path, meta: dict, privacy: str, publish_at: str | None, category: str,
           thumbnail: str | None, out: Path, channel: str | None = None) -> dict:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    yt = build("youtube", "v3", credentials=credentials(channel), cache_discovery=False)
    status = {"privacyStatus": "private" if publish_at else privacy, "selfDeclaredMadeForKids": False}
    if publish_at:
        status["publishAt"] = publish_at
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": category, "defaultLanguage": "ko", "defaultAudioLanguage": "ko"},
            "status": status}
    media = MediaFileUpload(str(video), chunksize=16 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp, tries = None, 0
    while resp is None:
        try:
            st, resp = req.next_chunk()
            if st:
                print("업로드 %d%%" % int(st.progress() * 100), flush=True)
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and tries < 6:
                tries += 1
                time.sleep(2 ** tries)
                continue
            raise
    vid = resp["id"]
    info = {"id": vid, "url": "https://youtu.be/%s" % vid, "studio": "https://studio.youtube.com/video/%s/edit" % vid,
            "privacy": resp.get("status", {}).get("privacyStatus"), "publishAt": publish_at,
            "title": meta["title"], "file": str(video), "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    if thumbnail:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumbnail)).execute()
            info["thumbnail"] = thumbnail
        except HttpError as e:  # 채널 인증(전화번호)이 안 됐으면 맞춤 썸네일이 거절된다
            info["thumbnail_error"] = str(e)[:200]
    info["channel"] = channel
    info["status"] = "uploaded"
    info["youtube_url"] = info["url"]
    jp = out / "youtube_upload.json"   # youtube_prepare.py 가 만든 값은 남기고 결과만 덧붙인다
    base = {}
    if jp.is_file():
        try:
            base = json.loads(jp.read_text(encoding="utf-8"))
        except ValueError:
            base = {}
    base.update(info)
    jp.write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--video", default=None)
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="unlisted")  # 차량 리뷰 스킬: 기본 일부공개(사용자 지시 2026-10-25)
    ap.add_argument("--publish-at", default=None, help="예약 공개 시각(ISO 8601, 예 2026-10-24T18:00:00+09:00)")
    ap.add_argument("--category", default="2", help="카테고리 id (2=자동차·교통 — 자동차 영상 기본, 2026-12-22 사용자 지시 / 24=엔터테인먼트, 25=뉴스/정치)")
    ap.add_argument("--thumbnail", default=None)
    ap.add_argument("--channel", default=None, help="채널 별칭(채널마다 토큰 따로: youtube/token_<별칭>.json)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = Path(a.out_dir)
    # youtube_prepare.py 결과(쿠팡 V3·V2 공통): 제목·설명·태그·원본 영상·선정 썸네일
    pj = {}
    if (out / "youtube_upload.json").is_file():
        try:
            pj = json.loads((out / "youtube_upload.json").read_text(encoding="utf-8"))
        except ValueError:
            pj = {}
    if (out / "설명.txt").is_file():
        meta = parse_desc(out / "설명.txt")
    elif pj.get("title"):
        tags = pj.get("tags") or [t for t in str(pj.get("tags_text", "")).split(",") if t.strip()]
        meta = limit_meta(pj["title"].strip(), (pj.get("description") or "").strip(),
                          list(dict.fromkeys(t.strip().lstrip("#") for t in tags))[:30])
    else:
        raise SystemExit("메타가 없습니다: OUT/설명.txt 또는 youtube_prepare.py 로 만든 youtube_upload.json 이 필요합니다.")
    if not a.video:
        # OAuth 는 크기 제한이 없으니 크롬용 압축본(_upload.mp4) 대신 원본을 올린다
        for k in ("original_video_path", "video_path"):
            v = pj.get(k)
            if v and Path(v).is_file() and not Path(v).stem.endswith("_upload"):
                a.video = v
                break
    if not a.thumbnail:
        if pj.get("best_thumbnail") and Path(pj["best_thumbnail"]).is_file():
            a.thumbnail = pj["best_thumbnail"]
        elif (out / "thumbnail.jpg").is_file():   # thumbnail.py 결과를 자동으로 함께 올린다
            a.thumbnail = str(out / "thumbnail.jpg")
    video = find_video(out, a.video)
    size = video.stat().st_size / 1e6
    print("파일   : %s (%.0f MB)" % (video, size))
    print("제목   : %s" % meta["title"])
    print("공개   : %s%s" % ("private(예약 %s)" % a.publish_at if a.publish_at else a.privacy, ""))
    print("태그   : %d개  %s" % (len(meta["tags"]), ", ".join(meta["tags"])))
    print("설명   : %d자" % len(meta["description"]))
    print("썸네일 : %s" % (a.thumbnail or "없음(유튜브 자동 선택)"))
    print("채널   : %s (토큰 %s)" % (a.channel or "기본", token_path(a.channel).name))
    if a.dry_run:
        print("\n(dry-run: 업로드하지 않음)")
        return
    prev = out / "youtube_upload.json"
    if prev.is_file():
        p = json.loads(prev.read_text(encoding="utf-8"))
        if p.get("status") == "uploaded" and p.get("file") == str(video) and p.get("channel") == a.channel:
            sys.exit("이 파일은 이미 이 채널에 업로드됨: %s (다시 올리려면 youtube_upload.json 의 status 를 지우고 실행)" % p.get("url"))
    info = upload(video, meta, a.privacy, a.publish_at, a.category, a.thumbnail, out, a.channel)
    print("\n업로드 완료: %s  (공개 범위: %s)\n스튜디오: %s" % (info["url"], info["privacy"], info["studio"]))


if __name__ == "__main__":
    _main()
