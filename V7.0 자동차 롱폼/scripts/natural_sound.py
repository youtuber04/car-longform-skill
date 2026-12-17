#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""현장음(소스 영상 원본 소리) 구간 — 내레이션을 잠깐 멈추고 소스의 함성·떼창·라이브를 그대로 들려준다.

레퍼런스(LRm6WlPIqXg)처럼 내레이션이 그 장면을 말한 직후 5~10초 동안 원본 소리를 크게 튼다.
scenes.json 의 현장음 씬:
  {"id": 201, "narration": "", "dur_sec": 7.0, "section": "...",
   "media": {"type": "footage", "clip": "N_xxx", ...},          # 같은 소스·같은 시각의 영상(입 모양·박자 맞음)
   "natsound": {"src": "source/youtube_ID.mp4", "start": 166.0, "dur": 7.0, "volume": 0.7}}
- 소스는 영상만 받아 두므로(소리 없음) 소리는 source/audio/<stem>.m4a 에서 자른다. 없으면 yt-dlp 로 소리만 받는다.
- 결과: OUT/natsound/<id>.wav (앞 0.25초·끝 0.5초 페이드) + scene["sfx"] 에 {"name": "natsound", ...} 1개.
- audio_fx.py 는 natsound 씬에 효과음을 얹지 않고 이 항목을 지키므로, 순서는 상관없지만 build_props 전에 돌린다.
- 현장음은 뉴스 앵커·내레이터 목소리가 없는 구간만 고른다(자동 자막으로 확인: 말이 없는 구간 = 함성/공연).

CLI:  python natural_sound.py <OUT_dir>
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass


def _audio_file(out: Path, src: str) -> Path:
    """source/youtube_ID.mp4 → source/audio/youtube_ID.m4a (없으면 소리만 다운로드)."""
    stem = Path(src).stem
    adir = out / "source" / "audio"
    for f in adir.glob(stem + ".*"):
        return f
    vid = stem.split("_", 1)[1] if stem.startswith("youtube_") else stem
    url = None
    man = out / "source" / "downloaded.json"
    if man.is_file():
        for v in json.loads(man.read_text(encoding="utf-8")).get("videos", []):
            if v.get("id") == vid:
                url = v.get("url")
    url = url or "https://www.youtube.com/watch?v=" + vid
    adir.mkdir(parents=True, exist_ok=True)
    ff = str(Path(toolpaths.ffmpeg()).parent)
    subprocess.run([sys.executable, "-m", "yt_dlp", "--ffmpeg-location", ff, "-f", "ba[ext=m4a]/ba",
                    "-o", str(adir / (stem + ".%(ext)s")), url], capture_output=True)
    for f in adir.glob(stem + ".*"):
        return f
    raise RuntimeError("소리 다운로드 실패: " + url)


def run(out: Path):
    sp = out / "scenes.json"
    data = json.loads(sp.read_text(encoding="utf-8"))
    (out / "natsound").mkdir(exist_ok=True)
    n = 0
    for sc in data.get("scenes", []):
        ns = sc.get("natsound")
        if not ns:
            continue
        src = _audio_file(out, ns["src"])
        dur = float(ns.get("dur", sc.get("dur_sec", 6)))
        dst = out / "natsound" / ("%s.wav" % sc["id"])
        subprocess.run([toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-ss", str(ns["start"]), "-t", str(dur),
                        "-i", str(src), "-ac", "2", "-ar", "44100",
                        "-af", "afade=t=in:d=0.25,afade=t=out:st=%.2f:d=0.5" % max(0.0, dur - 0.5), str(dst)],
                       check=True)
        sc["dur_sec"] = dur
        keep = [s for s in sc.get("sfx") or [] if s.get("name") != "natsound"]
        sc["sfx"] = keep + [{"name": "natsound", "src": "natsound/%s.wav" % sc["id"], "at": 0.0,
                             "volume": float(ns.get("volume", 0.7))}]
        n += 1
        print("현장음 %s: %s %.1f~%.1f초 (%.1fs)" % (sc["id"], src.name, ns["start"], ns["start"] + dur, dur))
    sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("현장음 %d구간, 합계 %.0f초" % (n, sum(float(s.get("dur_sec", 0)) for s in data["scenes"] if s.get("natsound"))))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
