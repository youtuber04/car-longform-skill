#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""소스 반복 점검 — scenes.json 의 footage 배정이 '반복'인지 렌더 전에 잡는다 (팡피디 V2.1).

사용자 지시(2026-10-25): 최종영상에서 소스영상이 반복되면 시청자가 이탈한다 → **절대 반복 금지**.
이 스크립트는 prepare_footage.py 로 배정(src/start_sec)된 뒤 돌려서 아래를 경고한다:
  1) 같은 클립이 **연속 씬**에 붙어 나옴(바로 티나는 반복) — 가장 나쁨
  2) 같은 클립이 **여러 씬**에서 과다 사용(기본 3회 초과)
  3) 같은 클립의 **같은(겹치는) 구간**이 두 번 이상 사용(cursor 되돌이 → 같은 그림 반복)
경고가 있으면 종료코드 1. 고치는 법: 더 다운로드 / 공식 홈페이지 캡처 / 구글 이미지 →
still_motion.py 로 켄번스 클립화 / 필요시 gen_image.py. 서로 다른 클립·구간으로 재배정 후 다시 점검.

CLI:
  python footage_variety.py <OUT> [--max-per-clip 3] [--min-gap 2.0]
  --min-gap: 같은 클립의 두 사용 구간이 이 초(기본 2.0)보다 적게 겹치지 않으면 '겹침'으로 본다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def scene_dur(sc: dict, out: Path) -> float:
    a = sc.get("audio")
    if a:
        p = out / a
        if p.is_file():
            try:
                import subprocess
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import toolpaths
                r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries",
                                    "format=duration", "-of", "csv=p=0", str(p)],
                                   capture_output=True, text=True)
                return float(r.stdout.strip())
            except Exception:
                pass
    return float(sc.get("dur_sec", 4.0))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--max-per-clip", type=int, default=3)
    ap.add_argument("--min-gap", type=float, default=2.0)
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    data = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])

    seq = []  # (scene_id, clip, start, end)
    for sc in scenes:
        m = sc.get("media", {}) or {}
        if m.get("type") != "footage":
            continue
        clip = m.get("clip") or (m.get("src", "").split("/")[-1].rsplit(".", 1)[0])
        if not clip:
            continue
        start = float(m.get("start_sec", 0.0))
        dur = scene_dur(sc, out) / float(m.get("rate", 1.0) or 1.0)
        seq.append((sc.get("id"), clip, start, start + dur))

    warns = []
    # 1) 연속 씬 같은 클립
    for i in range(1, len(seq)):
        if seq[i][1] == seq[i - 1][1]:
            warns.append("[연속반복] 씬 %s·%s 가 같은 클립 '%s' 를 연달아 사용 → 서로 다른 클립으로"
                         % (seq[i - 1][0], seq[i][0], seq[i][1]))
    # 2) 과다 사용
    from collections import defaultdict
    uses = defaultdict(list)
    for sid, clip, s, e in seq:
        uses[clip].append((sid, s, e))
    for clip, lst in uses.items():
        if len(lst) > a.max_per_clip:
            warns.append("[과다사용] 클립 '%s' 가 %d개 씬에서 사용(기준 %d) → 일부를 다른 소스로 교체: %s"
                         % (clip, len(lst), a.max_per_clip, ", ".join(str(x[0]) for x in lst)))
        # 3) 같은 구간 겹침
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                s1, e1 = lst[i][1], lst[i][2]
                s2, e2 = lst[j][1], lst[j][2]
                overlap = min(e1, e2) - max(s1, s2)
                if overlap > a.min_gap:
                    warns.append("[구간겹침] 클립 '%s' 씬 %s(%.1f~%.1f)·%s(%.1f~%.1f) 겹침 %.1fs → 다른 구간/소스로"
                                 % (clip, lst[i][0], s1, e1, lst[j][0], s2, e2, overlap))

    print("footage 씬 %d개 · 서로 다른 클립 %d개" % (len(seq), len(uses)))
    if not warns:
        print("반복 없음 ✅ (연속반복/과다사용/구간겹침 모두 통과)")
        return
    print("반복 경고 %d건 ⚠ — 렌더 전에 고칠 것:" % len(warns))
    for w in warns:
        print("  " + w)
    sys.exit(1)


if __name__ == "__main__":
    main()
