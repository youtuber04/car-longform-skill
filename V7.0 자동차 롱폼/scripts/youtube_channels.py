#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""업로드 대상 유튜브 채널 목록 관리 (youtube/channels.json).

OAuth 클라이언트(client_secret.json) 하나로 여러 채널에 올린다. 채널마다 토큰은 youtube/token_<별칭>.json.
미검증 프로덕션 앱의 OAuth 사용자 한도는 100명 → 최대 100개로 표시한다.

CLI:
  python youtube_channels.py list                                  # 넘버링 목록 + "등록된 채널 N개 / 최대 100개"
  python youtube_channels.py add --alias 팡드라이브 --email your_email@gmail.com [--note "자동차"]
  python youtube_channels.py remove --alias 팡드라이브
  python youtube_channels.py pick 2                                # 2번 채널의 별칭 출력(업로드 --channel 에 사용)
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

# 팡피디 V2.0 정보·뉴스 / V2.0 국뽕 / V3.0 쿠팡 공용(youtube_upload.py 와 같은 폴더)
YT_DIR = Path(os.environ.get("PANGPD_YT_DIR") or (Path.home() / ".claude" / "youtube_oauth"))
REG = YT_DIR / "channels.json"
MAX_CHANNELS = 100


def token_path(alias: str) -> Path:
    return YT_DIR / ("token_%s.json" % re.sub(r"[^\w\-가-힣]", "_", alias))


def load() -> list[dict]:
    if REG.is_file():
        try:
            return json.loads(REG.read_text(encoding="utf-8")).get("channels", [])
        except ValueError:
            return []
    return []


def save(chs: list[dict]):
    YT_DIR.mkdir(parents=True, exist_ok=True)
    REG.write_text(json.dumps({"max": MAX_CHANNELS, "channels": chs}, ensure_ascii=False, indent=1), encoding="utf-8")


def show(chs: list[dict]):
    print("<업로드할 유튜브 채널을 골라주세요>\n")
    if not chs:
        print("  (등록된 채널 없음)")
    for i, c in enumerate(chs, 1):
        auth = "인증됨" if token_path(c["alias"]).is_file() else "첫 업로드 때 '허용' 필요"
        note = (" · " + c["note"]) if c.get("note") else ""
        print("  %d. %s  (%s)%s  [%s]" % (i, c["alias"], c.get("email", "?"), note, auth))
    print("  %d. 신규 채널 등록 (채널의 구글 아이디를 알려주세요)" % (len(chs) + 1))
    print("\n등록된 채널 %d개 / 최대 %d개" % (len(chs), MAX_CHANNELS))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a_add = sub.add_parser("add")
    a_add.add_argument("--alias", required=True)
    a_add.add_argument("--email", required=True)
    a_add.add_argument("--note", default="")
    a_rm = sub.add_parser("remove")
    a_rm.add_argument("--alias", required=True)
    a_pk = sub.add_parser("pick")
    a_pk.add_argument("number", type=int)
    a = ap.parse_args()

    chs = load()
    if a.cmd == "list":
        show(chs)
    elif a.cmd == "add":
        if any(c["alias"] == a.alias for c in chs):
            sys.exit("이미 등록된 별칭: %s" % a.alias)
        if len(chs) >= MAX_CHANNELS:
            sys.exit("최대 %d개까지 등록됨 — 구글 앱 검증을 받아야 늘릴 수 있습니다." % MAX_CHANNELS)
        chs.append({"alias": a.alias, "email": a.email, "note": a.note,
                    "registered_at": time.strftime("%Y-%m-%d %H:%M")})
        save(chs)
        print("등록: %s (%s) → 첫 업로드 때 이 구글 계정으로 '허용' 1회" % (a.alias, a.email))
        show(chs)
    elif a.cmd == "remove":
        n = len(chs)
        chs = [c for c in chs if c["alias"] != a.alias]
        save(chs)
        print("삭제됨" if len(chs) < n else "없는 별칭")
    elif a.cmd == "pick":
        if not 1 <= a.number <= len(chs):
            sys.exit("번호 범위 밖: 1~%d" % len(chs))
        print(chs[a.number - 1]["alias"])


if __name__ == "__main__":
    main()
