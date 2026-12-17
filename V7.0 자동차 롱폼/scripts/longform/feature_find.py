# -*- coding: utf-8 -*-
"""문장 속 기능 = 화면 속 기능 (2026-11-22 GLC '빛나는 그릴' 지적) — 기능별 CLIP 검색.
python feature_find.py OUT features.json [prefix1,prefix2,...]
features.json: {"기능키": ["영어 설명1", "영어 설명2"], ...}
→ OUT/_search/feat.json  {기능키: [[소스, 시작초, 점수], ...상위 12]}  (1초 간격, 얼굴·글자 순간은 감점)
"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gpu_env  # noqa: E402
gpu_env.setup()
import numpy as np, torch, open_clip  # noqa: E402
from PIL import Image  # noqa: E402

OUT = Path(sys.argv[1]).resolve()
FEAT = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
PFX = tuple(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
dev = gpu_env.device()
model, _, prep = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k", device=dev)
tok = open_clip.get_tokenizer("ViT-B-32")
NEG = ["a close-up photo of a person's face", "a man talking to the camera", "large text and titles on a screen", "a black empty screen"]
keys = list(FEAT)
texts = [t for k in keys for t in FEAT[k]] + NEG
with torch.no_grad():
    T = model.encode_text(tok(texts).to(dev)); T = T / T.norm(dim=-1, keepdim=True)
B = json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))
bad = set(json.loads((OUT / "_badsrc.json").read_text(encoding="utf-8"))) if (OUT / "_badsrc.json").is_file() else set()
cache_p = OUT / "_search/feat_emb.npz"
emb = dict(np.load(cache_p, allow_pickle=True)) if cache_p.is_file() else {}
srcs = [p for p in sorted((OUT / "source").glob("*.mp4")) if p.stem not in B["ban"] and p.stem not in bad and (not PFX or p.stem.startswith(PFX))]
for p in srcs:
    if p.stem in emb:
        continue
    r = subprocess.run([FF, "-v", "error", "-i", str(p), "-vf", "fps=1,scale=224:224", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(r) // (224 * 224 * 3)
    if n == 0:
        continue
    fr = np.frombuffer(r[: n * 224 * 224 * 3], np.uint8).reshape(n, 224, 224, 3)
    E = []
    with torch.no_grad():
        for k in range(0, n, 64):
            x = torch.stack([prep(Image.fromarray(f)) for f in fr[k:k + 64]]).to(dev)
            I = model.encode_image(x); E.append((I / I.norm(dim=-1, keepdim=True)).cpu().numpy())
    emb[p.stem] = np.concatenate(E).astype(np.float16)
    print("임베딩", p.stem, n, flush=True)
np.savez(cache_p, **emb)
Tn = T.cpu().numpy().astype(np.float32)
res = {}
for ki, k in enumerate(keys):
    i0 = sum(len(FEAT[x]) for x in keys[:ki]); i1 = i0 + len(FEAT[k])
    cand = []
    for s in srcs:
        if s.stem not in emb:
            continue
        E = emb[s.stem].astype(np.float32)
        sim = E @ Tn.T
        f = sim[:, i0:i1].max(1); neg = sim[:, len(texts) - len(NEG):].max(1)
        sc = f - np.maximum(0, neg - 0.22) * 2
        for t in range(1, len(sc) - 4):
            cand.append((float(sc[t:t + 4].mean()), s.stem, t))
    cand.sort(reverse=True)
    top, used = [], {}
    for sc, st, t in cand:
        if any(abs(t - u) < 15 for u in used.get(st, [])) or len(used.get(st, [])) >= 2:
            continue
        used.setdefault(st, []).append(t); top.append([st, t, round(sc, 3)])
        if len(top) >= 12:
            break
    res[k] = top
(OUT / "_search/feat.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
for k in keys:
    print(k, res[k][:4])
