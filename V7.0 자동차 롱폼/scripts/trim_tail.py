# -*- coding: utf-8 -*-
"""문장 끝 무음 자르기 — TTS 가 다 읽으면 바로 다음 장면 (사용자 지시 2026-11-18, 머스크 다음먹거리 1:52 '100만 대' 카드).
모든 내레이션 음성(audio/NN.wav, natsound 제외)에서 말이 끝난 뒤 무음이 0.3초를 넘으면 0.25초만 남기고 자른다.
motion_min5.py 로 붙였던 5초 패딩도 여기서 같이 잘린다(5초 규칙 폐지). 원본은 audio/_pre_trim/ 에 한 번만 보관.
길이가 바뀐 모션 장면은 media/NN_motion.mp4 를 지우고 _redo_motion.txt 에 넣는다 → 그래프(charts/*)·_asm/v 캐시도 지운다.
사용: python trim_tail.py OUT   (TTS·잡음 정리 뒤, build.py render 전)"""
import json, os, re, shutil, sys, wave, glob
import numpy as np
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
OUT = sys.argv[1]; os.chdir(OUT)
D = json.load(open("scenes.json", encoding="utf-8"))["scenes"]
os.makedirs("audio/_pre_trim", exist_ok=True)
ch, mot = [], []
for s in D:
    if s.get("natsound") or not s.get("audio"): continue
    p = s["audio"]; b = "audio/_pre_trim/" + os.path.basename(p)
    if not os.path.exists(b): shutil.copy2(p, b)
    w = wave.open(p); prm = w.getparams(); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16); w.close()
    env = np.abs(a.astype(float)); idx = np.where(env > env.max() * 0.03)[0]
    end = idx[-1] / sr if len(idx) else len(a) / sr
    if len(a) / sr - end <= 0.3: continue
    a2 = a[:int((end + 0.25) * sr)].astype(float); f = int(0.05 * sr); a2[-f:] *= np.linspace(1, 0, f)
    o = wave.open(p, "wb"); o.setparams(prm); o.writeframes(a2.astype(np.int16).tobytes()); o.close()
    ch.append(s["id"])
    if s["media"].get("type") == "motion":
        mot.append(str(s["id"]))
        for m in glob.glob("media/%02d_motion.mp4" % s["id"]): os.remove(m)
if mot:
    old = [x for x in re.split(r"[,\s]+", open("_redo_motion.txt").read()) if x] if os.path.exists("_redo_motion.txt") else []
    open("_redo_motion.txt", "w").write(",".join(sorted(set(old + mot), key=int)))
if ch:
    for f in glob.glob("charts/*.mp4"): os.remove(f)
    shutil.rmtree("_asm/v", ignore_errors=True)
print("끝 무음 자른 문장 %d개 · 다시 렌더할 모션 %s" % (len(ch), ",".join(mot) or "없음"))
