# -*- coding: utf-8 -*-
"""영상에서 '계속 움직이는' 구간 찾기 — 1초 블록마다 프레임 변화량(320px, 10fps) → 길이 dur 동안 가장 약한 1초가 가장 센 시작점"""
import subprocess, sys, json
from pathlib import Path
import numpy as np
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
CACHE = {}


def motion_profile(src):
    if src in CACHE:
        return CACHE[src]
    r = subprocess.run([FF, "-v", "error", "-i", str(src), "-vf", "fps=10,scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(r, np.uint8)[: (len(r) // 14400) * 14400].reshape(-1, 90, 160).astype(np.float32)
    df = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)) if len(fr) > 1 else np.zeros(1)
    sec = np.array([df[i * 10:(i + 1) * 10].mean() for i in range(len(df) // 10)])
    CACHE[src] = sec
    return sec


def best_window(src, dur, avoid=()):
    sec = motion_profile(src); n = int(np.ceil(dur))
    best, bs = None, -1
    for s in range(1, max(2, len(sec) - n - 1)):
        if any(not (s + n <= a or s >= b) for a, b in avoid):
            continue
        w = sec[s:s + n]
        if len(w) < n:
            break
        sc = float(np.percentile(w, 10))
        if sc > bs:
            best, bs = s, sc
    return best, bs


if __name__ == "__main__":
    print(best_window(sys.argv[1], float(sys.argv[2])))
