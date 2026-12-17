# -*- coding: utf-8 -*-
"""무료 로컬 TTS — Qwen3-TTS(내 컴퓨터 그래픽카드, 2026-11-05 사용자 지시).
GPU 환경 E:/asr_venv 의 파이썬으로 '한 번에 여러 문장'을 만든다(모델을 한 번만 불러오려고 일괄 처리).
  run_batch([(text, out_wav), ...], speaker="sohee", size="1.7B")
목소리: sohee = 한국어 원어민 여자(자연스러움) / eric·ryan·aiden·dylan = 남자(영어권 억양, 한국어 어색할 수 있음).
속도(RTX 2070 실측): 1.7B 는 말하는 길이의 약 3.7배 시간(10분 영상 ≈ 35~40분), 0.6B 는 약 4배. 비용 0원.
모델 저장: E:/hf_home (처음 한 번 내려받음, 1.7B 약 4.5GB)."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

GPU_PY = r"E:/asr_venv/Scripts/python.exe"
HERE = Path(__file__).resolve().parent

WORKER = """
import sys, json, os, time
sys.path.insert(0, SCRIPTS_DIR)
import gpu_env; gpu_env.setup()
os.environ.setdefault("HF_HOME", "E:/hf_home")
import torch, soundfile as sf, numpy as np
from qwen_tts import Qwen3TTSModel
job = json.load(open(sys.argv[1], encoding="utf-8"))
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-" + job["size"] + "-CustomVoice", device_map="cuda:0", dtype=torch.bfloat16)
for text, out in job["items"]:
    t = time.time()
    w, sr = m.generate_custom_voice(text=text, language="Korean", speaker=job["speaker"])
    w = w[0] if isinstance(w, list) else w
    w = np.asarray(w, dtype=np.float32)
    if sr != 24000:   # 다른 엔진과 같은 24kHz 모노로 맞춤
        idx = np.round(np.arange(0, len(w), sr / 24000)).astype(int); w = w[idx[idx < len(w)]]; sr = 24000
    sf.write(out, w, sr, subtype="PCM_16")
    print("ok   " + os.path.basename(out) + "  (%.1fs)" % (time.time() - t), flush=True)
"""


def available():
    return Path(GPU_PY).is_file()


def run_batch(items, speaker="sohee", size="1.7B"):
    if not available():
        raise SystemExit("Qwen3 TTS 환경이 없습니다: %s (E:/asr_venv 에 torch cu128 + qwen-tts 설치 필요)" % GPU_PY)
    if not items:
        return
    with tempfile.TemporaryDirectory() as td:
        jf = Path(td) / "job.json"
        wf = Path(td) / "w.py"
        jf.write_text(json.dumps({"items": [[t, str(o)] for t, o in items], "speaker": speaker, "size": size},
                                 ensure_ascii=False), encoding="utf-8")
        wf.write_text("SCRIPTS_DIR = %r\n" % str(HERE.parent) + WORKER, encoding="utf-8")
        env = dict(os.environ, HF_HOME="E:/hf_home", PYTHONIOENCODING="utf-8")
        p = subprocess.Popen([GPU_PY, str(wf), str(jf)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace", env=env)
        tail = []
        for line in p.stdout:
            tail = (tail + [line.rstrip()])[-15:]
            if line.startswith("ok "):
                print(line.rstrip(), flush=True)
        if p.wait() != 0:
            print("\n".join(tail))
            raise RuntimeError("Qwen3 TTS 실패(코드 %s)" % p.returncode)
