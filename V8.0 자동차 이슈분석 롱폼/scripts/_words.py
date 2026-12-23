# -*- coding: utf-8 -*-
"""오마이TV 원본 음성(omy.wav)의 인용 후보 구간을 faster-whisper 로 단어 시각까지 받아쓰기 → _target/words.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/scripts"))
try:
    import gpu_env; gpu_env.setup()
except Exception:
    pass
from faster_whisper import WhisperModel
import soundfile as sf
OUT = Path(__file__).resolve().parent
W = [(60, 85), (155, 175), (218, 272), (262, 330), (338, 365), (400, 440), (434, 482), (484, 522), (655, 668)]
audio, sr = sf.read(str(OUT / "_target/omy.wav"), dtype="float32")
if audio.ndim > 1: audio = audio.mean(1)
import numpy as np
from scipy.signal import resample_poly
a16 = resample_poly(audio, 16000, sr).astype(np.float32)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
res = []
for a, b in W:
    segs, _ = m.transcribe(a16[int(a * 16000):int(b * 16000)], language="ko", word_timestamps=True, vad_filter=False)
    for s in segs:
        for w in s.words:
            res.append([round(a + w.start, 2), round(a + w.end, 2), w.word])
    res.append([b, b, "|"])
(OUT / "_target/words.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
print("단어", len(res))
