# -*- coding: utf-8 -*-
"""원본 소리 구간(audio/nat_*.wav) 받아쓰기 → 번역용 문장 목록(2026-11-01).
python nat_transcribe.py OUT [zh|en|ja ...]   (GPU faster-whisper large-v3, torch 가 있는 파이썬으로 실행 — 예: E:/lexus_venv)
결과: OUT/_nat_split.json {"nat_NN": [[시작, 끝, 원문문장], ...]} — 문장부호로 나누고 글자 수 비율로 시각 배분.
다음: Claude 가 각 문장을 한국어로 번역해 OUT/_nat_ko.json 에 같은 모양으로 저장 → test_sound_breaks.py → assemble_ffmpeg.py
"""
import os, sys, glob, json, re, wave
import numpy as np
import torch
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), 'lib'))   # cublas64_12 못 찾는 문제
os.environ['PATH'] = os.path.join(os.path.dirname(torch.__file__), 'lib') + ';' + os.environ['PATH']
from faster_whisper import WhisperModel
OUT = sys.argv[1]; LANG = sys.argv[2] if len(sys.argv) > 2 else "zh"
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
res = {}
for f in sorted(glob.glob(os.path.join(OUT, "audio", "nat_*.wav"))):
    w = wave.open(f); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    idx = np.round(np.arange(0, len(a), sr / 16000)).astype(int); a = a[idx[idx < len(a)]]
    segs, _ = m.transcribe(a, language=LANG, vad_filter=True, vad_parameters={"min_silence_duration_ms": 300})
    L = []
    for s in segs:
        parts = [p for p in re.split(r'(?<=[。!?！？,，.])', s.text.strip()) if p.strip()]
        mg = []
        for p in parts:
            if mg and len(mg[-1]) < 8: mg[-1] += p
            else: mg.append(p)
        tot = sum(len(p) for p in mg) or 1; x = s.start
        for p in mg:
            d = (s.end - s.start) * len(p) / tot; L.append([round(x, 2), round(x + d, 2), p]); x += d
    res[os.path.basename(f)[:-4]] = L
    print(os.path.basename(f), len(L), flush=True)
json.dump(res, open(os.path.join(OUT, "_nat_split.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
