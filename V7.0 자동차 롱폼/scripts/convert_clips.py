# -*- coding: utf-8 -*-
"""map.json 의 클립을 footage/<키>.mp4 로 변환만 한다(scenes.json 은 건드리지 않음 — TTS 와 동시에 돌려도 안전).
실행: python convert_clips.py <OUT>"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_footage as pf

OUT = Path(sys.argv[1]).resolve()
mp = json.loads((OUT / "map.json").read_text(encoding="utf-8"))
(OUT / "footage").mkdir(exist_ok=True)
for k, c in mp.items():
    dst = OUT / "footage" / ("%s.mp4" % k)
    if dst.is_file() and dst.stat().st_size > 0:
        continue
    pf.normalize(OUT / c["src"], dst, float(c.get("start", 0)), float(c.get("dur", 90)), c.get("crop"), c.get("blur"))
    print("ok", k, round(pf._dur(dst), 1), flush=True)
