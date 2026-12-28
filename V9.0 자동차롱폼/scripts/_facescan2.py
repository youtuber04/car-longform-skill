# -*- coding: utf-8 -*-
"""배정된 각 장면의 '원본 구간'을 바로 검사(렌더 불필요). 얼굴 있으면 그 구간을 badwin 에 넣고 장면 수를 출력.
E:/asr_venv/Scripts/python.exe _facescan2.py"""
import json, os, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np, cv2
OUT = Path(__file__).resolve().parent
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
MODEL = str(Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/models/face_yunet.onnx")
asc = os.path.join(tempfile.gettempdir(), "face_yunet.onnx")
if not os.path.isfile(asc):
    shutil.copy2(MODEL, asc)
W, H = 640, 360
det = cv2.FaceDetectorYN.create(asc, "", (W, H), score_threshold=0.80)
det.setInputSize((W, H))
pl = json.loads((OUT / "_plan.json").read_text(encoding="utf-8"))
B = json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))
bw = B.setdefault("badwin", {})
minarea = 0.004 * W * H
hits = []
for k, v in pl.items():
    c = v.get("clip")
    if not c or not c.get("src"):
        continue
    src, st, ln = c["src"], float(c["start"]), float(c["len"])
    p = OUT / "source" / (src + ".mp4")
    face = False
    for frac in (0.1, 0.35, 0.6, 0.85):
        t = st + ln * frac
        b = subprocess.run([FF, "-v", "error", "-ss", "%.2f" % t, "-i", str(p), "-frames:v", "1", "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(b) != W * H * 3:
            continue
        fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        n, faces = det.detect(fr)
        if faces is not None and any(f[2] * f[3] >= minarea for f in faces):
            face = True
            break
    if face:
        hits.append((int(k), src))
        bw.setdefault(src, []).append([max(0, st - 0.8), st + ln + 0.8])
(OUT / "_search/ban.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
for sid, src in sorted(hits):
    print(sid, src)
print("FACES", len(hits))
