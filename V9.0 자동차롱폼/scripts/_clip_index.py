# -*- coding: utf-8 -*-
"""모든 소스(source/*.mp4)를 1초마다 CLIP(ViT-B-32 laion2b) 임베딩 → _search/clipemb/<stem>.npy
대본 문장별 화면 맞춤 배정(_match_assign.py)에 쓴다."""
import glob, os, subprocess, sys
import numpy as np, torch, open_clip
from PIL import Image

OUT = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(OUT, "_search", "clipemb"); os.makedirs(D, exist_ok=True)
model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
model.eval(); torch.set_num_threads(max(4, os.cpu_count() - 2))
W = H = 224
for f in sorted(glob.glob(os.path.join(OUT, "source", "*.mp4"))):
    stem = os.path.basename(f)[:-4]; dst = os.path.join(D, stem + ".npy")
    if os.path.isfile(dst):
        continue
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", "fps=1,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H),
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    raw = np.frombuffer(p.stdout, np.uint8)
    n = raw.size // (W * H * 3)
    if n == 0:
        print("빈", stem); continue
    fr = raw[: n * W * H * 3].reshape(n, H, W, 3)
    embs = []
    with torch.no_grad():
        for i in range(0, n, 64):
            x = torch.stack([pre(Image.fromarray(a)) for a in fr[i:i + 64]])
            e = model.encode_image(x); e = e / e.norm(dim=-1, keepdim=True); embs.append(e.numpy().astype(np.float16))
    np.save(dst, np.concatenate(embs)); print(stem, n, flush=True)
print("끝")
