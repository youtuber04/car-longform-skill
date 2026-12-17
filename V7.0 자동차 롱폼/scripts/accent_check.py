# -*- coding: utf-8 -*-
"""모션그래픽 강조 단어(파란 글자) 검사 — 렌더 전 관문 (2026-10-25 사용자 지시, 차량 리뷰 V2.3).

강조는 그 문장의 **핵심 단어**(주어가 되는 대상·결정적 사실·핵심 형용사)에만 준다.
실제로 틀린 예: "편한 건 사실이다"에서 '건'(→ '편한'), "경찰관 등 2명 사망"에서 '등'(→ '경찰관'/'사망'),
"막아 줬어야 했다"에서 '줬어야'(→ '막아'), "테슬라 · 중국차 비교"에서 '·'.
이 스크립트는 accent_word_index 가 범위 밖이거나, 금지 단어(의존명사·조사·보조용언·기호)를 가리키면 실패한다.
  python accent_check.py <OUT>        → 문제 목록 + exit 1 / 문제 없으면 "강조 단어 OK"
"""
import json
import re
import sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
# 강조하면 안 되는 단어(그 자체로 뜻이 약한 말)
STOP = {"건", "것", "게", "등", "수", "때", "중", "뒤", "전", "후", "위", "및", "또", "더", "이", "그", "저", "그", "꼭",
        "줬어야", "있었다", "했다", "한다", "된다", "있는", "없는", "하는", "있었던", "말", "번", "편", "·", "=", "vs",
        "-", "/", "|", "?", "!", "그래서", "그래야", "그럼", "제", "내", "몇", "새"}
JOSA_ONLY = re.compile(r"^[은는이가을를의에도만로와과]$")


def bad_word(w):
    core = w.strip(",.?!'\"()")
    return (not core) or core in STOP or JOSA_ONLY.match(core) or re.fullmatch(r"[·=\-/|?!]+", core)


def main():
    d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
    probs = []
    for s in d["scenes"]:
        m = s.get("media") or {}
        if m.get("kind") not in ("headline", "type3d"):
            continue
        v = m.get("vars") or {}
        words = str(v.get("text", "")).split()
        a = v.get("accent_word_index")
        if a is None:
            continue
        if not isinstance(a, int) or not (0 <= a < len(words)):
            probs.append("%s: 강조 위치 %s 가 범위 밖 (%s)" % (s["id"], a, " ".join(words)))
            continue
        if bad_word(words[a]):
            probs.append("%s: '%s' 는 핵심 단어가 아님 (%s)" % (s["id"], words[a], " ".join(words)))
    if probs:
        print("강조 단어 문제 %d건:" % len(probs))
        for p in probs:
            print("  " + p)
        sys.exit(1)
    print("강조 단어 OK")


if __name__ == "__main__":
    main()
