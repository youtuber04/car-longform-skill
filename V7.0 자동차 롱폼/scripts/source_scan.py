# -*- coding: utf-8 -*-
"""소스 영상 자동 점검(2026-10-26): 2초마다 프레임을 뽑아
  ① 사람 얼굴(YuNet, 화면의 0.5% 이상 크기) ② 자막·제목 글자(RapidOCR, 화면 위 18%·아래 32% 띠에 있는 큰 글자)
  ③ 화면 중앙의 큰 글자(높이 6% 이상 — 제목 카드)
가 보이는 구간을 찾아 OUT/_scan_bad.json 에 {"source/xxx.mp4": [[a,b], ...]} 로 쌓는다(assign 이 이 구간을 피한다).
인포테인먼트 화면의 작은 UI 글자는 걸지 않는다(OTA 장면에 필요).
  python source_scan.py <OUT> [--workers 4] [--only id1,id2]
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
FP = os.path.expanduser("~/ffmpeg/bin/ffprobe.exe")
MODEL = str(Path(__file__).resolve().parent.parent / "assets" / "models" / "face_yunet.onnx")
STEP = 3.0
W, H = 640, 360

_det = _ocr = None


def _init():
    global _det, _ocr
    import cv2
    from rapidocr_onnxruntime import RapidOCR
    # OpenCV 는 한글이 든 경로의 모델을 못 읽는다 → 영문 경로로 복사해 쓴다
    import shutil, tempfile
    asc = os.path.join(tempfile.gettempdir(), "face_yunet.onnx")
    if not os.path.isfile(asc):
        shutil.copy2(MODEL, asc)
    _det = cv2.FaceDetectorYN.create(asc, "", (W, H), score_threshold=0.75)
    _ocr = RapidOCR()


def frames(path):
    p = subprocess.Popen([FF, "-v", "error", "-i", str(path), "-an", "-vf", "fps=1/%g,scale=%d:%d" % (STEP, W, H),
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    k = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield k * STEP, np.frombuffer(b, np.uint8).reshape(H, W, 3)
        k += 1
    p.wait()


def scan(path):
    if _det is None:
        _init()
    bad = []
    for t, img in frames(path):
        why = None
        _, faces = _det.detect(img)
        if faces is not None:
            for f in faces:
                if f[2] * f[3] > 0.005 * W * H:
                    why = "face"
                    break
        if not why:
            # 속도: 자막이 박히는 위·아래 띠만 OCR (가운데 큰 제목은 아래 '가운데 띠'에서 큰 글자만)
            hits = []
            for (ya, yb) in ((0, 0.20), (0.66, 1.0), (0.30, 0.62)):
                band = img[int(ya * H):int(yb * H)]
                res, _ = _ocr(band)
                for box, txt, conf in (res or []):
                    ys = [p_[1] + ya * H for p_ in box]
                    hits.append((box, txt, conf, ys))
                if hits and ya < 0.3:
                    break
            for box, txt, conf, ys in hits:
                if float(conf) < 0.6 or len(txt.strip()) < 2:
                    continue
                y0, y1 = min(ys) / H, max(ys) / H
                hgt = y1 - y0
                if (y1 < 0.18 or y0 > 0.68) and hgt > 0.035:
                    why = "text"
                    break
                if hgt > 0.06:
                    why = "title"
                    break
        if why:
            bad.append([round(max(0.0, t - STEP / 2), 1), round(t + STEP / 2, 1), why])
    # 붙은 구간 합치기
    merged = []
    for a, b, w in bad:
        if merged and a <= merged[-1][1] + 0.01:
            merged[-1][1] = b
        else:
            merged.append([a, b, w])
    return str(path), merged


def main():
    out = Path(sys.argv[1]).resolve()
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    dbp = out / "_scan_bad.json"
    db = json.loads(dbp.read_text(encoding="utf-8")) if dbp.is_file() else {}
    vids = sorted(p for p in (out / "source").glob("youtube_*.*") if p.suffix in (".mp4", ".webm"))
    todo = [p for p in vids if ("source/" + p.name) not in db and (not only or any(o in p.name for o in only))]
    print("점검할 소스 %d개" % len(todo), flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for path, merged in ex.map(scan, todo):
            key = "source/" + Path(path).name
            db[key] = merged
            tot = sum(b - a for a, b, _ in merged)
            print("%s  제외 %d구간 %.0f초" % (Path(path).name, len(merged), tot), flush=True)
            dbp.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
