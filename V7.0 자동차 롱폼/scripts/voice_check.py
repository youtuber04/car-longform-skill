#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TTS 후 '남자 목소리인지' 검증 관문 (2026-10-28 지커7GT 사고 — voice 필드 버그로 전부 여자 Fola 로 나왔는데
그대로 완성·전달됨). Charon 은 남자(기본주파수 F0 대략 110~150Hz). audio/*.wav 여러 개의 F0 를 재서
중앙값이 높으면(여자) 실패(exit 1)로 알린다 → voice_name 이 안 먹은 것이니 TTS 를 다시 만들어야 한다.

  OUT_DIR=<OUT> python voice_check.py          # OUT/audio/*.wav 검사
  python voice_check.py <OUT>
남자면 exit 0 ("OK 남자"), 여자로 의심되면 exit 1 (어느 씬이 높은지 함께 출력).
"""
import glob
import os
import re
import sys
import wave
from pathlib import Path

import numpy as np

OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and not sys.argv[1].startswith("-") \
    else Path(os.environ.get("OUT_DIR") or Path.cwd()).resolve()
MALE_MAX = 165.0  # F0 중앙값이 이보다 높으면 여자로 판단

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def f0_p25(path):
    """유성음 구간 자기상관 F0 의 25퍼센타일(기본주파수에 가깝다). 옥타브 오류에 강하다."""
    w = wave.open(str(path))
    sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    w.close()
    if a.size == 0:
        return None
    a = a / (abs(a).max() + 1e-9)
    win, hop = int(sr * 0.05), int(sr * 0.025)
    lo, hi = int(sr / 260), int(sr / 70)   # 70~260Hz
    best = []
    for i in range(0, len(a) - win, hop):
        s = a[i:i + win] * np.hanning(win)
        if (s ** 2).mean() < 0.02:
            continue
        c = np.correlate(s, s, "full")[win - 1:]
        if c[0] <= 0 or hi >= len(c):
            continue
        best.append(sr / (lo + int(np.argmax(c[lo:hi]))))
    return float(np.percentile(best, 25)) if best else None


def main():
    files = sorted(f for f in glob.glob(str(OUT / "audio" / "*.wav"))
                   if re.fullmatch(r"\d+\.wav", os.path.basename(f)))
    if not files:
        print("audio/*.wav 없음:", OUT / "audio")
        sys.exit(2)
    # 고르게 표본 추출(최대 20개)
    step = max(1, len(files) // 20)
    samp = files[::step][:20]
    vals = []
    high = []
    for f in samp:
        v = f0_p25(f)
        if v is None:
            continue
        vals.append(v)
        if v > MALE_MAX:
            high.append((os.path.basename(f), round(v)))
    if not vals:
        print("F0 측정 실패(무음?)")
        sys.exit(2)
    med = float(np.median(vals))
    print("표본 %d개 F0 중앙값 %.0fHz (기준 남자<=%.0f)" % (len(vals), med, MALE_MAX))
    if med <= MALE_MAX:
        print("OK 남자 목소리(Charon). 높게 측정된 샘플(억양):", high[:6])
        sys.exit(0)
    print("!! 여자 목소리 의심 — voice_name 이 안 먹었을 수 있다. TTS 를 Charon 으로 다시 생성하라.")
    print("   높은 샘플:", high[:12])
    sys.exit(1)


if __name__ == "__main__":
    main()
