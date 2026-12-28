# -*- coding: utf-8 -*-
"""소스마다 1초 단위 '큰 글자'·'얼굴' 표시 → _search/tfmask.json {stem: {"text":[초...], "face":[초...]}}
(2026-12-20 BYD 편: 공식 광고에 광고 문구·다른 나라 말 자막·인물 얼굴이 많음 → 배정 때 그 초를 피한다)
- 글자: RapidOCR, 640x360 프레임에서 글자 상자 높이 ≥ 11px(화면 3%) 이고 'BYD' 로고 글자만이 아닌 것.
  (아주 작은 면책 문구는 허용 — 높이 11px 미만)
- 얼굴: OpenCV YuNet score≥0.8, 얼굴 폭 ≥ 18px(640 기준).
python _textface_mask.py [작업 수(기본 4)]  — 이미 한 소스는 건너뜀
"""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
MASK = OUT / "_search/tfmask.json"
W, H = 640, 360
YN = str(Path.home() / ".claude/skills/V3.0 차량리뷰 롱폼/assets/models/face_yunet.onnx")
OKTXT = re.compile(r"^[\W_]*(BYD|B\s*Y\s*D|BUILD YOUR DREAMS)?[\W_]*$", re.I)


def scan(stem):
    import cv2
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR()
    asc = os.path.join(tempfile.gettempdir(), "face_yunet.onnx")
    if not os.path.isfile(asc):
        shutil.copy(YN, asc)
    det = cv2.FaceDetectorYN.create(asc, "", (W, H), score_threshold=0.80)
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(OUT / "source" / (stem + ".mp4")), "-vf",
                        "fps=1,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H),
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    raw = np.frombuffer(p.stdout, np.uint8); n = raw.size // (W * H * 3)
    fr = raw[: n * W * H * 3].reshape(n, H, W, 3)
    text, face = [], []
    for i in range(n):
        im = np.ascontiguousarray(fr[i])
        r, _ = ocr(im)
        for box, s, conf in (r or []):
            ys = [pt[1] for pt in box]; h = max(ys) - min(ys)
            if float(conf) > 0.6 and h >= 11 and not OKTXT.match(s.strip()):
                text.append(i); break
        _, fs = det.detect(im)
        if fs is not None and any(f[2] >= 18 for f in fs):
            face.append(i)
    return stem, {"text": text, "face": face, "n": n}


if __name__ == "__main__":
    M = json.loads(MASK.read_text(encoding="utf-8")) if MASK.is_file() else {}
    ban = set(json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))["ban"])
    todo = [p.stem for p in sorted((OUT / "source").glob("*.mp4")) if p.stem not in M and p.stem not in ban]
    print("검사할 소스", len(todo), flush=True)
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
        for k, (stem, m) in enumerate(ex.map(scan, todo)):
            M[stem] = m
            if k % 10 == 0:
                MASK.write_text(json.dumps(M), encoding="utf-8"); print(k, stem, "글자", len(m["text"]), "얼굴", len(m["face"]), "/", m["n"], flush=True)
    MASK.write_text(json.dumps(M), encoding="utf-8"); print("끝", len(M))
