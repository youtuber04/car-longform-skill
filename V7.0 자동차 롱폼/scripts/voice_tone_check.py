# -*- coding: utf-8 -*-
"""목소리 사운드 체크(2026-11-22 사용자 지시): 문장마다 TTS 음성의 '톤(음높이)'과 '말 빠르기'를 재서
영상 전체 기준보다 튀게 높거나(하이톤) 빠르게 읽은 문장을 찾아낸다.
  python voice_tone_check.py OUT            → OUT/_voice_tone.json (+ 문제 문장 목록 출력)
기준: 영상 전체 중앙값 대비 F0 중앙값 +2 반음 넘으면 하이톤, 음절/초 +15% 넘으면 빠름,
      F0 상위 10% 가 중앙값 +9 반음 넘으면 소리 지르듯 튐. 문제 문장은 voice_tone_fix.py 가 다시 만든다."""
import json, math, re, sys
from pathlib import Path
import numpy as np
import parselmouth

OUT = Path(sys.argv[1]).resolve()
D = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
HI_ST, FAST, SPIKE_ST = 2.0, 1.15, 9.0   # 고음 튐은 +9반음부터(음높이 측정의 옥타브 튐 오탐 방지)


def syll(t):
    return len(re.findall(r"[가-힣]", t)) + len(re.findall(r"[0-9A-Za-z]", t)) * 0.8


def measure(p):
    snd = parselmouth.Sound(str(p))
    f0 = snd.to_pitch_ac(time_step=0.01, pitch_floor=60, pitch_ceiling=420).selected_array["frequency"]; f0 = f0[f0 > 0]
    a = snd.values[0]; sr = snd.sampling_frequency
    env = np.abs(a); idx = np.where(env > env.max() * 0.03)[0] if env.size else []
    speech = (idx[-1] - idx[0]) / sr if len(idx) else 0.0
    return (float(np.median(f0)) if len(f0) else 0.0, float(np.percentile(f0, 90)) if len(f0) else 0.0, speech)


def check(out=OUT, quiet=False):
    d = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    rows = []
    for s in d["scenes"]:
        if s.get("natsound") or not s.get("audio") or not (out / s["audio"]).is_file():
            continue
        med, p90, sp = measure(out / s["audio"])
        t = s.get("narration", "")
        rows.append({"id": s["id"], "audio": s["audio"], "text": t, "f0": round(med, 1), "f0p90": round(p90, 1),
                     "speech": round(sp, 2), "rate": round(syll(t) / sp, 2) if sp > 0.3 else 0})
    F0 = float(np.median([r["f0"] for r in rows if r["f0"]])); RATE = float(np.median([r["rate"] for r in rows if r["rate"]]))
    if (out / "_voice_tone_base.json").is_file():   # 처음 녹음 기준 고정(다시 만든 문장 때문에 기준이 움직이지 않게)
        _b = json.loads((out / "_voice_tone_base.json").read_text(encoding="utf-8")); F0, RATE = _b["f0"], _b["rate"]
    st = lambda a, b: 12 * math.log2(a / b) if a and b else 0
    bad = []
    for r in rows:
        why = []
        if st(r["f0"], F0) > HI_ST:
            why.append("하이톤 +%.1f반음" % st(r["f0"], F0))
        if st(r["f0"], F0) < -HI_ST:
            why.append("너무 낮음 %.1f반음" % st(r["f0"], F0))
        if r["rate"] and r["rate"] < RATE * (2 - FAST):
            why.append("느림 %.0f%%" % (r["rate"] / RATE * 100))
        if r["rate"] > RATE * FAST:
            why.append("빠름 %.0f%%" % (r["rate"] / RATE * 100))
        if st(r["f0p90"], F0) > SPIKE_ST:
            why.append("튀는 고음 +%.1f반음" % st(r["f0p90"], F0))
        r["why"] = why
        if why:
            bad.append(r)
    (out / "_voice_tone.json").write_text(json.dumps({"f0_median": F0, "rate_median": RATE, "rows": rows, "bad": [r["id"] for r in bad]},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
    if not quiet:
        print("기준 톤 %.0fHz · 기준 빠르기 %.2f음절/초 · 문제 문장 %d개 / %d" % (F0, RATE, len(bad), len(rows)))
        for r in bad:
            print("  %s  %s  | %s" % (r["id"], ", ".join(r["why"]), r["text"][:40]))
    return F0, RATE, bad


if __name__ == "__main__":
    check()
