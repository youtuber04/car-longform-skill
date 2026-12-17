# -*- coding: utf-8 -*-
"""영상 인코더 선택(2026-11-05 사용자 지시): RTX 2070 의 인코딩 전용 칩(NVENC)으로 클립 자르기·조립을 돌린다.
NVENC 가 안 되면(드라이버가 낮아 ffmpeg 가 거부 등) 자동으로 libx264(CPU)로 돌아간다 — 결과물은 같은 H.264.
    import venc
    args = venc.args("high")   # 조립 최종본(고화질)   → ["-c:v","h264_nvenc",...] 또는 ["-c:v","libx264",...]
    args = venc.args("mid")    # 클립 자르기·중간 파일
    args = venc.args("cut")    # 프레임 맞춤 캐시(아주 고화질)
환경변수 PANGPD_VENC=cpu 면 강제로 CPU.
※ 지금 ffmpeg(~/ffmpeg/bin) 는 NVENC API 13.1 → NVIDIA 드라이버 610 이상 필요(2026-11-05 기준 설치 581.29 → 자동 CPU)."""
import os, subprocess, json, time
from pathlib import Path
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
_CACHE = Path(os.environ.get("TEMP", ".")) / "pangpd_nvenc_probe.json"
_OK = None

def nvenc_ok():
    global _OK
    if _OK is not None: return _OK
    if os.environ.get("PANGPD_VENC", "").lower() == "cpu":
        _OK = False; return _OK
    try:   # 하루 동안 결과 재사용(드라이버 바꾸면 이 파일 지우거나 하루 뒤 다시 검사)
        c = json.loads(_CACHE.read_text())
        if time.time() - c["t"] < 86400: _OK = c["ok"]; return _OK
    except Exception: pass
    r = subprocess.run([FF, "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x144:d=0.2", "-c:v", "h264_nvenc",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    _OK = (r.returncode == 0)
    try: _CACHE.write_text(json.dumps({"ok": _OK, "t": time.time()}))
    except Exception: pass
    return _OK

def args(q="mid"):
    """q: high(최종) / mid(클립) / cut(조립용 프레임 맞춤 캐시)"""
    if nvenc_ok():
        cq = {"high": "19", "mid": "20", "cut": "16"}[q]
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", cq, "-b:v", "0",
                "-spatial-aq", "1", "-pix_fmt", "yuv420p"]
    crf = {"high": "19", "mid": "18", "cut": "15"}[q]
    pre = {"high": "medium", "mid": "veryfast", "cut": "veryfast"}[q]
    return ["-c:v", "libx264", "-preset", pre, "-crf", crf, "-pix_fmt", "yuv420p"]

def name():
    return "NVENC(GPU)" if nvenc_ok() else "libx264(CPU)"
