# -*- coding: utf-8 -*-
"""구글 제미나이 배경음악을 영상 전체에 깐다(사용자 지시 2026-11-08 — 배경음악은 제미나이로, Suno·Mixkit·직접 합성 대신).
- 재료: OUT/_bgm/bgm_1.mp3, bgm_2.mp3 … (gemini_bgm_collect.py 로 모음, 제미나이 「음악」·표준·연주곡)
- 곡마다 앞뒤 조용한 부분(제미나이 곡 끝 2.5~7초 페이드)을 잘라 4초 등전력 디졸브로 잇고, 처음 1초 페이드인·끝 4초 페이드아웃
- 모자라면 처음 곡부터 다시 이어 붙이되 경고(제미나이에서 더 만드는 게 원칙) / 0.5초 음량이 중앙값보다 20dB 넘게 꺼지는 '구멍'이 있으면 멈춤
- 결과: OUT/_bed/music_full.wav 를 scenes.json 첫 장면 sfx 에 {"kind": "music", "volume": 0.30} 로 넣는다 → assemble_ffmpeg.py 가 그대로 섞음
  (kind 에 'bgm' 이 들어가면 assemble 이 건너뛰므로 'music'. natsound(원본 소리) 구간 포함 영상 전체에 깔린다)
python gemini_bgm_mix.py "OUT" [--volume 0.30]
wb_audio.py·sfx_calm.py 뒤, assemble_ffmpeg.py 앞에 돌린다(다시 돌려도 music 항목만 바뀜).
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
SR = 24000
OUT = Path(sys.argv[1]).resolve()
VOL = float(sys.argv[sys.argv.index("--volume") + 1]) if "--volume" in sys.argv else 0.30


def read_wav(p):
    w = wave.open(str(p)); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close(); return a


def wav_dur(p):
    w = wave.open(str(p)); d = w.getnframes() / float(w.getframerate()); w.close(); return d


sp = OUT / "scenes.json"; d = json.loads(sp.read_text(encoding="utf-8"))
total = sum(wav_dur(OUT / s["audio"]) for s in d["scenes"])
(OUT / "_bed").mkdir(exist_ok=True)
files = sorted((OUT / "_bgm").glob("bgm_*.mp3"), key=lambda p: int(p.stem.split("_")[1]))
tracks = []
for src in files:
    t = OUT / "_bed" / ("m_%s.wav" % src.stem)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SR), "-af", "loudnorm=I=-16:TP=-2:LRA=11", str(t)], check=True)
    x = read_wav(t)
    fr = int(0.1 * SR); rms = np.array([np.sqrt(np.mean(x[i:i + fr] ** 2) + 1e-12) for i in range(0, len(x) - fr, fr)])
    loud = np.where(rms > np.median(rms) * 0.3)[0]   # 곡 앞뒤 페이드까지 잘라 곡 사이 빈틈 방지(2026-11-10)
    if len(loud):
        x = x[loud[0] * fr:(loud[-1] + 1) * fr]
    tracks.append(x)
if not tracks:
    raise SystemExit("배경음악 없음: 제미나이에서 만들어 gemini_bgm_collect.py 로 OUT/_bgm/bgm_N.mp3 에 모은다")
xf = 4 * SR; need = int((total + 1) * SR); m = np.zeros(0, np.float32); k = 0
if sum(len(t) - xf for t in tracks) < need:
    print("[경고] 제미나이 곡 합계 %.1f분 < 영상 %.1f분 — 제미나이에서 더 만들 것(지금은 처음 곡부터 다시 이어 붙임)" % (sum(map(len, tracks)) / SR / 60, total / 60))
th = np.linspace(0, np.pi / 2, xf)
while len(m) < need:
    tr = tracks[k % len(tracks)].copy(); k += 1
    if len(m) == 0:
        m = tr; continue
    m[-xf:] = m[-xf:] * np.cos(th) + tr[:xf] * np.sin(th)
    m = np.concatenate([m, tr[xf:]])
m = m[:need]
h = SR // 2; seg = np.array([np.sqrt(np.mean(m[i:i + h] ** 2) + 1e-12) for i in range(SR, len(m) - 5 * SR, h)])
holes = np.where(seg < np.median(seg) * 0.1)[0]
if len(holes):
    raise SystemExit("배경음악 구멍(20dB 이상 꺼짐) %d곳 — 첫 위치 %.1f초. 곡 순서·자르기를 고친다" % (len(holes), 1 + holes[0] * 0.5))
fo = 4 * SR; m[-fo:] *= np.linspace(1, 0, fo); m[:SR] *= np.linspace(0, 1, SR)
w = wave.open(str(OUT / "_bed" / "music_full.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(m, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
for s in d["scenes"]:
    s["sfx"] = [e for e in (s.get("sfx") or []) if e.get("kind") != "music"]
d["scenes"][0]["sfx"].append({"src": "_bed/music_full.wav", "at": 0, "volume": VOL, "kind": "music"})
d["bgm_source"] = "Google Gemini 음악 생성(사용자 계정, Google 생성형 AI 이용약관)"
sp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("제미나이 배경음악 OK — %d곡, %.1f분 영상 전체, 볼륨 %.0f%%" % (len(tracks), total / 60, VOL * 100))
