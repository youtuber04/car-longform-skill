# -*- coding: utf-8 -*-
"""TTS 잡음 정리(2026-11-08 FSD 영상 확정 순서). 기준: 이웃 샘플 튐(>0.35) 초당 0.5회.
1) python retts.py "OUT" 0.5   → 잡음 문장만 temperature 0.5 로 5번까지 다시, 더 깨끗하면 교체
2) python retts.py "OUT" 0.2   → 같은 방식 2라운드
3) python retts.py "OUT" local → 그래도 남은 문장은 '튀는 지점 ±25ms' 만 저역통과(9000→7500→6500Hz)로 덮어 목소리는 그대로
   (남은 것은 파형을 보고 부드러운 큰 파형=정상 발음이면 그대로 둔다)
원본은 audio/_pre_retts/ 에 보관.
"""
import json
import os
import shutil
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

OUT = Path(sys.argv[1]).resolve(); mode = sys.argv[2]
SK = Path(__file__).resolve().parents[1]
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
sp = OUT / "scenes_tts.json"
d = json.loads((sp if sp.is_file() else OUT / "scenes.json").read_text(encoding="utf-8"))
sc = [s for s in d["scenes"] if not s.get("natsound")]
bk = OUT / "audio" / "_pre_retts"; bk.mkdir(exist_ok=True)


def rd(p):
    w = wave.open(str(p)); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; sr = w.getframerate(); w.close(); return a, sr


def rate(a, sr):
    return float((np.abs(np.diff(a)) > 0.35).sum() / (len(a) / sr))


if mode != "local":
    os.environ["KIE_TTS_TEMPERATURE"] = mode; os.environ["KIE_TTS_QC_TRIES"] = "5"; os.environ["KIE_TTS_LOWPASS_OVER"] = "999"
    sys.path.insert(0, str(SK)); sys.path.insert(0, str(SK / "engines"))
    import engine_kie as E

    _PRON = sorted((json.loads((OUT / "scenes.json").read_text(encoding="utf-8")).get("pronounce") or {}).items(), key=lambda kv: -len(kv[0]))

    def _say(s):   # 2026-11-22: 읽기 사전(pronounce)·tts_text 를 재녹음에도 적용 (v15 → 브이십오버전)
        x = (s.get("tts_text") or s["narration"]).strip()
        for k, v in _PRON:
            x = x.replace(k, v)
        return x

    def job(i):
        s = sc[i]; p = OUT / s["audio"]; old = E.crackle_rate(p)
        if old <= 0.5:
            return None
        if (OUT / "audio" / "_nodes" / ("%d.json" % int(s["id"]))).is_file():
            return None   # 노드별 조각 녹음 장면(motion_nodes.py) — 통째로 다시 녹음하면 항목 시각이 어긋난다(2026-11-15 사고)
        tmp = OUT / "audio" / ("_r_%s" % p.name)
        try:
            E.tts(_say(s), tmp, voice="Charon", verbose=False, prev_text=sc[i - 1]["narration"] if i else "",
                  next_text=sc[i + 1]["narration"] if i + 1 < len(sc) else "")
        except Exception as e:  # noqa: BLE001
            return (p.name, old, "오류 %s" % e)
        new = E.crackle_rate(tmp)
        if new < old:
            if not (bk / p.name).is_file():
                shutil.copy2(p, bk / p.name)
            tmp.replace(p); return (p.name, round(old, 2), round(new, 2))
        tmp.unlink(missing_ok=True); return (p.name, round(old, 2), "유지")
    with ThreadPoolExecutor(4) as ex:
        res = [x for x in ex.map(job, range(len(sc))) if x]
    for x in res:
        print(*x)
else:
    for s in sc:
        p = OUT / s["audio"]; a, sr = rd(p); r0 = rate(a, sr)
        if r0 <= 0.5:
            continue
        for f in (9000, 7500, 6500):
            subprocess.run([FF, "-v", "error", "-y", "-i", str(p), "-af", "lowpass=f=%d:poles=2,lowpass=f=%d:poles=2" % (f, f),
                            "-ar", str(sr), "-ac", "1", str(OUT / "audio" / "_lp.wav")], check=True)
            lp, _ = rd(OUT / "audio" / "_lp.wav"); lp = lp[:len(a)]
            m = np.zeros(len(a), np.float32)
            for i in np.where(np.abs(np.diff(a)) > 0.35)[0]:
                m[max(0, i - int(.025 * sr)):i + int(.025 * sr)] = 1
            k = int(.005 * sr); m = np.convolve(m, np.ones(k) / k, "same")
            b = a * (1 - m) + lp * m
            if rate(b, sr) <= 0.5:
                break
        if not (bk / p.name).is_file():
            shutil.copy2(p, bk / p.name)
        w = wave.open(str(p), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(b, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        print(p.name, round(r0, 2), "→", round(rate(b, sr), 2), "%dHz" % f)
    (OUT / "audio" / "_lp.wav").unlink(missing_ok=True)
left = [s["audio"] for s in sc if rate(*rd(OUT / s["audio"])) > 0.5]
print("남은 잡음 문장 %d %s" % (len(left), left[:10]))
