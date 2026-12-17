#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""최종 영상 음량 마스터링 — 유튜브 기준 -14 LUFS, 트루 피크 -1.5 dBTP (2-pass loudnorm, 영상은 복사).

근거: OpenMontage creative/sound-design.md·long-form.md 의 플랫폼 기준(YouTube -14 LUFS / -1.5 dBTP).
유튜브는 큰 소리만 줄이고 작은 소리는 키워 주지 않으므로, -17~-19 LUFS 로 렌더된 영상은 다른 영상보다 작게 들린다.

CLI:
  python master_audio.py <입력.mp4> [출력.mp4]      # 출력 생략 시 <입력>_master.mp4
  python master_audio.py <입력.mp4> --check          # 측정만
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

TARGET_I, TARGET_TP, TARGET_LRA = -14.0, -1.5, 11.0


def measure(src: Path) -> dict:
    r = subprocess.run([toolpaths.ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-vn",
                        "-af", "loudnorm=I=%s:TP=%s:LRA=%s:print_format=json" % (TARGET_I, TARGET_TP, TARGET_LRA),
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("음량 측정 실패: " + r.stderr[-400:])
    return json.loads(m.group(0))


def master(src: Path, dst: Path) -> dict:
    m = measure(src)
    af = ("loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={mi}:measured_TP={mtp}:measured_LRA={mlra}:"
          "measured_thresh={mth}:offset={off}:linear=true").format(
        I=TARGET_I, TP=TARGET_TP, LRA=TARGET_LRA, mi=m["input_i"], mtp=m["input_tp"], mlra=m["input_lra"],
        mth=m["input_thresh"], off=m["target_offset"])
    # 선형 보정으로 키우면 피크가 넘칠 수 있어 뒤에 리미터(-3 dBFS — AAC 인코딩 후 트루 피크가 1~2 dB 오르는 것까지 감안)를 건다
    af += ",alimiter=limit=0.70:attack=3:release=60:level=false"
    subprocess.run([toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-i", str(src), "-map", "0:v", "-map", "0:a",
                    "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
                    "-movflags", "+faststart", str(dst)], check=True)
    after = measure(dst)
    return {"before_I": float(m["input_i"]), "before_TP": float(m["input_tp"]),
            "after_I": float(after["input_i"]), "after_TP": float(after["input_tp"])}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    if "--check" in sys.argv:
        m = measure(src)
        print("음량: %.1f LUFS, 트루 피크 %.1f dBTP (목표 %.0f LUFS / %.1f dBTP)"
              % (float(m["input_i"]), float(m["input_tp"]), TARGET_I, TARGET_TP))
        return
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else \
        src.with_name(src.stem + "_master" + src.suffix)
    r = master(src, dst)
    print("마스터링: %.1f → %.1f LUFS, 피크 %.1f → %.1f dBTP → %s"
          % (r["before_I"], r["after_I"], r["before_TP"], r["after_TP"], dst.name))


if __name__ == "__main__":
    main()
