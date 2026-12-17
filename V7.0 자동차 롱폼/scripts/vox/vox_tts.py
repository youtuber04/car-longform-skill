# -*- coding: utf-8 -*-
"""VoxCPM2 로컬 TTS 로 영상 전체 문장 녹음 (kie API 대체, 사용자 확정 2026-11-21).
VoxCPM venv 파이썬으로 실행:
  "<VoxCPM-main>/.venv/Scripts/python.exe" -X utf8 vox_tts.py OUT [--only 3,5,9] [--redo]
- scenes.json 의 각 장면 narration → kn() 한글 읽기 → audio/NN.wav (24 kHz 모노 16비트, 기존 파일 이름 그대로)
- 기존(kie) 녹음은 처음 한 번 audio/_kie/ 로 옮겨 둔다. 끝난 문장은 audio/_vox_done/NN 표시 → 다시 돌리면 이어서.
- 길이 이상(말 늘어짐·잘림)이면 시드를 바꿔 최대 3번 다시.
- 끝나면 scenes.json 을 scenes_tts.json·scenes_script.json 으로 복사(build.py render 용).
"""
import json, shutil, sys, time
from pathlib import Path
import numpy as np
import soundfile as sf
import torch, torchaudio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kn import kn  # noqa: E402

OUT = Path(sys.argv[1]).resolve()
ONLY = None
if "--only" in sys.argv:
    ONLY = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
REDO = "--redo" in sys.argv
MODEL = r"C:\Users\mycom\VoxCPM\pretrained_models\VoxCPM2"   # 2026-11-23 옮겨짐(옛 VoxCPM-main 은 비어 있음) — 파이썬도 C:/Users/mycom/VoxCPM/.venv/Scripts/python.exe
REF = str(HERE.parent.parent / "assets" / "voice_ref" / "ref_charon.wav")
# 영상마다 다른 목소리: OUT/_voice_ref.txt 에 기준 wav 경로(예: 사용자 본인 목소리 my_voice.wav) — 2026-12-08
_vr = Path(sys.argv[1]).resolve() / "_voice_ref.txt"
if _vr.is_file() and _vr.read_text(encoding="utf-8").strip():
    REF = _vr.read_text(encoding="utf-8").strip()
print("기준 목소리:", REF, flush=True)
EXTRA = {}
if (OUT / "_kn_extra.json").is_file():
    EXTRA = json.loads((OUT / "_kn_extra.json").read_text(encoding="utf-8"))
SR_OUT = 24000

import voxcpm.model.voxcpm2 as _v2  # noqa: E402
_v2.pick_runtime_dtype = lambda device, configured: "float16"   # RTX 2070 은 bf16 미지원
from voxcpm import VoxCPM  # noqa: E402

D = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
AUD = OUT / "audio"; AUD.mkdir(exist_ok=True)
KIE = AUD / "_kie"; DONE = AUD / "_vox_done"; DONE.mkdir(exist_ok=True)
if not KIE.exists():
    KIE.mkdir()
    for f in AUD.glob("*.wav"):
        shutil.move(str(f), str(KIE / f.name))

t0 = time.time()
model = VoxCPM.from_pretrained(MODEL, load_denoiser=False, optimize=False, device="cuda")
SR = int(model.tts_model.sample_rate)
print("모델 준비 %d초" % (time.time() - t0), flush=True)

todo = [s for s in D["scenes"] if (s.get("narration") or "").strip() and not s.get("natsound")]
if ONLY:
    todo = [s for s in todo if s["id"] in ONLY]
log = []
for k, s in enumerate(todo):
    name = Path(s["audio"]).name
    mark = DONE / name
    if mark.exists() and not REDO and (OUT / s["audio"]).is_file():
        continue
    text = kn(s["narration"], EXTRA)
    nch = len(text.replace(" ", ""))
    lo, hi = nch * 0.07, nch * 0.32 + 1.5
    a = time.time(); best = None
    for tr, seed in enumerate((42, 7, 123)):
        with torch.inference_mode():
            w = np.asarray(model.generate(text=text, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, seed=seed), dtype=np.float32)
        du = len(w) / SR
        best = w
        if lo <= du <= hi:
            break
        print("  다시(%d) %s 길이 %.1f초 기준 %.1f~%.1f" % (tr + 1, name, du, lo, hi), flush=True)
    w = torchaudio.functional.resample(torch.from_numpy(best).unsqueeze(0), SR, SR_OUT).squeeze(0).numpy()
    peak = float(np.abs(w).max() or 1)
    if peak > 0.97:
        w = w * (0.97 / peak)
    sf.write(str(OUT / s["audio"]), w, SR_OUT, subtype="PCM_16")
    mark.write_text(text, encoding="utf-8")
    log.append({"id": s["id"], "sec": round(len(w) / SR_OUT, 2), "text": text})
    print("%d/%d %s %.1f초 (%.0f초 걸림)" % (k + 1, len(todo), name, len(w) / SR_OUT, time.time() - a), flush=True)

for f in ("scenes_tts.json", "scenes_script.json"):
    shutil.copy2(OUT / "scenes.json", OUT / f)
(OUT / "_vox_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
print("녹음 완료 %d문장 · %.0f분" % (len(log), (time.time() - t0) / 60))
