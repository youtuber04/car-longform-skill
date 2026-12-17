# -*- coding: utf-8 -*-
"""하이톤 문장 다른 시드 후보 녹음 (VoxCPM venv 로 실행, kie 안 씀 — 2026-11-29)
vox_tts.py 는 시드가 (42,7,123) 고정이라 --redo 해도 같은 소리 → 이 스크립트로 다른 시드 후보를 audio/_cand/NN_seed.wav 로 만들고
pick_take.py 로 기준 톤(_voice_tone_base.json)에 가장 가까운 것을 고른다.
"<VoxCPM>/.venv/Scripts/python.exe" -X utf8 vox_cand.py OUT 5,6,12 11,99,2024,555
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf, torch, torchaudio
VX = Path(__file__).resolve().parent
sys.path.insert(0, str(VX))
from kn import kn
OUT = Path(sys.argv[1]).resolve(); IDS = [int(x) for x in sys.argv[2].split(",")]
SEEDS = [int(x) for x in sys.argv[3].split(",")]
import voxcpm.model.voxcpm2 as _v2
_v2.pick_runtime_dtype = lambda device, configured: "float16"
from voxcpm import VoxCPM
REF = str(VX.parent.parent / "assets" / "voice_ref" / "ref_charon.wav")
# 영상마다 다른 목소리: OUT/_voice_ref.txt 에 기준 wav 경로(예: 사용자 본인 목소리 my_voice.wav) — 2026-12-08
_vr = Path(sys.argv[1]).resolve() / "_voice_ref.txt"
if _vr.is_file() and _vr.read_text(encoding="utf-8").strip():
    REF = _vr.read_text(encoding="utf-8").strip()
print("기준 목소리:", REF, flush=True)
EXTRA = json.loads((OUT / "_kn_extra.json").read_text(encoding="utf-8")) if (OUT / "_kn_extra.json").is_file() else {}
D = {s["id"]: s for s in json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))["scenes"]}
model = VoxCPM.from_pretrained(r"C:\Users\mycom\VoxCPM\pretrained_models\VoxCPM2", load_denoiser=False, optimize=False, device="cuda")
SR = int(model.tts_model.sample_rate)
C = OUT / "audio" / "_cand"; C.mkdir(exist_ok=True)
for i in IDS:
    text = kn(D[i]["narration"], EXTRA)
    for sd in SEEDS:
        if (C / ("%02d_%d.wav" % (i, sd))).is_file():
            continue
        with torch.inference_mode():
            w = np.asarray(model.generate(text=text, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, seed=sd), dtype=np.float32)
        w = torchaudio.functional.resample(torch.from_numpy(w).unsqueeze(0), SR, 24000).squeeze(0).numpy()
        pk = float(np.abs(w).max() or 1)
        if pk > 0.97: w = w * (0.97 / pk)
        sf.write(str(C / ("%02d_%d.wav" % (i, sd))), w, 24000, subtype="PCM_16")
    print("후보", i, flush=True)
