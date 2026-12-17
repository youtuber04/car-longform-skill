# -*- coding: utf-8 -*-
"""하이톤 문장: 원래 녹음 + audio/_cand 후보 중 기준 톤에 가장 가까운 것을 audio/NN.wav 로 (원본은 audio/_hitone_orig) — 2026-11-29
python pick_take.py OUT   (시스템 파이썬, parselmouth 필요)"""
import json, math, shutil, sys
from pathlib import Path
OUT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.argv = [sys.argv[0], str(OUT)]
import voice_tone_check as V
B = json.load(open(OUT / "_voice_tone_base.json")); F0, RATE = B["f0"], B["rate"]
D = {s["id"]: s for s in json.load(open(OUT / "scenes.json", encoding="utf-8"))["scenes"]}
st = lambda a, b: 12 * math.log2(a / b) if a and b else 0
bak = OUT / "audio/_hitone_orig"; bak.mkdir(exist_ok=True)
for p in sorted({int(f.name.split("_")[0]) for f in (OUT / "audio/_cand").glob("*.wav")}):
    cands = [OUT / ("audio/%02d.wav" % p)] + sorted((OUT / "audio/_cand").glob("%02d_*.wav" % p))
    rows = []
    for c in cands:
        med, p90, sp = V.measure(c)
        rate = V.syll(D[p]["narration"]) / sp if sp > .3 else 0
        bad = abs(st(med, F0)) + max(0, st(p90, F0) - 9) * 2 + max(0, abs(rate / RATE - 1) - .15) * 10
        rows.append((bad, c, st(med, F0), rate / RATE))
    rows.sort(key=lambda r: r[0]); b = rows[0]
    print("%3d  %s  %+.1f반음 속도 %.0f%%" % (p, b[1].name, b[2], b[3] * 100))
    if b[1] != cands[0]:
        if not (bak / cands[0].name).exists(): shutil.copy2(cands[0], bak / cands[0].name)
        shutil.copy2(b[1], cands[0])
