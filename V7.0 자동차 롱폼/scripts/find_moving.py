#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배경 실사 클립의 '1초 이상 멈춤 없이 지속적으로 움직이는' 구간을 소스에서 찾는다
(2026-10-28 지커7GT — 완성본 배경 정지 재발 방지). 읽기 전용(소스만 디코드).

- 각 배경 클립(map.json)의 **필요 길이** = 그 클립을 쓰는 가장 긴 씬 이상(모션 bg_start+dur, footage 는 순차합)
  + margin. 짧으면 배경 영상이 끝나 마지막 프레임에서 정지하므로 길이를 씬 이상으로 잡는다.
- 소스를 3fps/160px 로 디코드해 프레임간 평균 휘도차(tblend difference + signalstats YAVG)로 움직임을 재고,
  구간 안 1초 슬라이딩 평균의 최솟값(= 가장 안 움직이는 1초)을 최대화하는 시작점을 고른다.
- 결과: OUT/moving_windows.json  {clip: {src,start,dur,sustained_motion,crop}}  → recut 에 그대로 사용.
  sustained_motion 이 낮은(<2.5) 클립은 움직임이 약하니 다른 소스·2D 일러스트로 대체 권장.

  python find_moving.py <OUT> [--cap 600] [--only clipA,clipB]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

FPS = 3


def motion_profile(ff, src, cap):
    vf = ("fps=%d,scale=160:-2,format=gray,tblend=all_mode=difference,"
          "signalstats,metadata=print:key=lavfi.signalstats.YAVG" % FPS)
    p = subprocess.run([ff, "-hide_banner", "-nostats", "-t", str(cap), "-i", str(src),
                        "-an", "-sn", "-vf", vf, "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [float(x) for x in re.findall(r"YAVG=([0-9.]+)", p.stderr)]


def sustained_min(prof, s_idx, n_idx):
    win = FPS
    seg = prof[s_idx:s_idx + n_idx]
    if len(seg) < n_idx:
        return -1
    mins = 1e9
    for i in range(0, len(seg) - win + 1):
        m = sum(seg[i:i + win]) / win
        if m < mins:
            mins = m
    return mins


def required_lengths(out: Path):
    mp = json.loads((out / "map.json").read_text(encoding="utf-8"))
    sc = json.loads((out / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    use_mot, use_foot = defaultdict(list), defaultdict(list)
    for s in sc:
        m = s.get("media", {}) or {}
        d = float(s.get("dur_sec", 4))
        if m.get("type") == "motion":
            bg = (m.get("bg") or "").replace("footage/", "").replace(".mp4", "")
            if bg:
                use_mot[bg].append(float(m.get("bg_start", 0) or 0) + d)
        elif m.get("type") == "footage":
            clip = m.get("clip") or ""
            if clip:
                use_foot[clip].append(d)
    req = {}
    for clip in mp:
        if mp[clip].get("image"):
            continue
        need = max(max(use_mot.get(clip, [0]) or [0]), sum(use_foot.get(clip, [])))
        if need > 0:
            req[clip] = round(need + 0.6, 2)
    return mp, req


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--cap", type=int, default=600, help="소스별 스캔 상한 초(기본 600)")
    ap.add_argument("--only", default=None, help="쉼표구분 클립 이름만")
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    ff = toolpaths.ffmpeg()
    mp, req = required_lengths(out)
    if a.only:
        keep = set(x.strip() for x in a.only.split(","))
        req = {k: v for k, v in req.items() if k in keep}
    print("대상 클립 %d개" % len(req), flush=True)

    srcs = defaultdict(list)
    for c in req:
        srcs[mp[c]["src"]].append(c)
    profiles = {}
    for src in srcs:
        print("[scan]", os.path.basename(src), flush=True)
        profiles[src] = motion_profile(ff, out / src, a.cap)
        print("   frames=%d" % len(profiles[src]), flush=True)

    result, used = {}, defaultdict(list)
    for src, clips in srcs.items():
        prof = profiles[src]
        total = len(prof)
        for c in sorted(clips, key=lambda x: -req[x]):
            L = req[c] + 0.6
            n = int(L * FPS)
            best, bestscore = None, -1
            cur = float(mp[c].get("start", 0))
            step = max(1, int(0.5 * FPS))
            for s in range(0, max(1, total - n), step):
                score = sustained_min(prof, s, n)
                if score < 0:
                    continue
                st = s / FPS
                if abs(st - cur) < 2.0:
                    score *= 0.6
                for (us, ue) in used[src]:
                    if st < ue and st + L > us:
                        score *= 0.7
                if score > bestscore:
                    bestscore, best = score, st
            if best is None:
                best = 0.0
            result[c] = {"src": mp[c]["src"], "start": round(best, 2), "dur": round(req[c], 2),
                         "sustained_motion": round(bestscore, 2), "crop": mp[c].get("crop")}
            used[src].append((best, best + L))
            print("  %-12s -> start=%.1f dur=%.1f sustained=%.2f (was %.1f)"
                  % (c, best, req[c], bestscore, cur), flush=True)

    (out / "moving_windows.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    weak = [c for c, v in result.items() if v["sustained_motion"] < 2.5]
    print("\nDONE -> moving_windows.json. 움직임 약함(대체 권장):", weak)


if __name__ == "__main__":
    main()
