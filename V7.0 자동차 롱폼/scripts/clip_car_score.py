# -*- coding: utf-8 -*-
"""소스 영상 0.5초마다 CLIP 판별 → 차가 또렷한지(+) / 사람 얼굴·사람 위주·글자·로고·검은 화면(-) 점수 → _search/clip.json
E:/asr_venv/Scripts/python.exe clip_car_score.py "OUT"
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/scripts"))
import gpu_env  # noqa: E402
gpu_env.setup()
import numpy as np  # noqa: E402
import torch  # noqa: E402
import open_clip  # noqa: E402
from PIL import Image  # noqa: E402

OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
dev = gpu_env.device()
model, _, prep = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k", device=dev)
tok = open_clip.get_tokenizer("ViT-B-32")
GOOD = ["a photo of a car driving on a road", "a photo of the exterior of a car", "a car parked in a showroom",
        "a close-up of a car headlight or wheel", "an aerial shot of a car on a road", "the interior dashboard of a car"]
BAD = ["a close-up photo of a person's face", "people talking to each other", "a person dancing or posing",
       "large text and titles on a screen", "a logo on a plain background", "a black empty screen",
       "children playing", "an animal", "a landscape without any car", "a building interior without any car"]
with torch.no_grad():
    T = model.encode_text(tok(GOOD + BAD).to(dev)); T = T / T.norm(dim=-1, keepdim=True)
B = json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))
cache_p = OUT / "_search/clip.json"
cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.is_file() else {}
srcs = [p for p in sorted((OUT / "source").glob("*.mp4")) if p.stem not in B["ban"] and p.stem not in cache]
for i, p in enumerate(srcs):
    r = subprocess.run([FF, "-v", "error", "-i", str(p), "-vf", "fps=2,scale=224:224", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(r) // (224 * 224 * 3)
    if n == 0:
        continue
    fr = np.frombuffer(r[: n * 224 * 224 * 3], np.uint8).reshape(n, 224, 224, 3)
    sc = []
    with torch.no_grad():
        for k in range(0, n, 64):
            x = torch.stack([prep(Image.fromarray(f)) for f in fr[k:k + 64]]).to(dev)
            I = model.encode_image(x); I = I / I.norm(dim=-1, keepdim=True)
            pr = (100 * I @ T.T).softmax(dim=-1).cpu().numpy()
            sc += list(pr[:, :len(GOOD)].sum(1) - pr[:, len(GOOD):].sum(1))
    cache[p.stem] = [round(float(v), 3) for v in sc]
    if i % 10 == 0:
        print(i, len(srcs), p.stem, round(float(np.mean(sc)), 2), flush=True)
        cache_p.write_text(json.dumps(cache), encoding="utf-8")
cache_p.write_text(json.dumps(cache), encoding="utf-8")
print("완료", len(cache))
