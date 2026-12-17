#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다운로드한 소스 영상(유튜브/틱톡/IG/FB 등)을 정리해 scenes.json 에 꽂는다.

1) 정규화: zip 이면 안의 가장 큰 영상 추출 → H.264 1920x1080 30fps **무음** mp4 로 변환
   (ProRes .mov 는 Remotion 에서 무겁고, 원본 소리는 어차피 쓰지 않는다)
   → OUT/footage/<clip>.mp4  (이미 있으면 건너뜀)
2) 배정: media.type=="footage" 이고 media.clip 이 있는 씬에
   src="footage/<clip>.mp4" 와 start_sec 을 넣는다. 같은 클립을 여러 씬이 쓰면
   TTS 길이만큼 구간을 이어 붙여 서로 다른 장면이 나오게 한다(클립 끝에 닿으면 처음으로).

map.json 형식: {"crowd": "C:/.../people-walking....mp4", "docs": "C:/.../x.mov", ...}

CLI:
  python prepare_footage.py <OUT_dir> --map map.json
  python prepare_footage.py <OUT_dir>              # 정규화 없이 배정만
"""

from __future__ import annotations
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264

import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
MAX_SEC = 90  # 긴 원본은 앞 90초만(뉴스 컷엔 충분, 변환 시간 절약)
MIN_RATE = 0.55  # 짧은 클립을 씬 길이에 맞출 때 허용하는 가장 느린 재생 배율


def _dur(path: Path) -> float:
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _unzip_video(zpath: Path) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="envato_zip_"))
    with zipfile.ZipFile(zpath) as z:
        vids = [i for i in z.infolist() if Path(i.filename).suffix.lower() in VIDEO_EXT]
        if not vids:
            raise RuntimeError("zip 안에 영상 없음: %s" % zpath.name)
        best = max(vids, key=lambda i: i.file_size)
        z.extract(best, tmp)
        return tmp / best.filename


def _vcodec(path: Path) -> str:
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    # 최신 ffprobe 는 stream_group 으로 같은 스트림을 한 번 더 출력하므로 첫 줄만 쓴다
    lines = [x.strip().strip(",") for x in r.stdout.splitlines() if x.strip()]
    return lines[0].lower() if lines else ""


def _fix_prores_color(src: Path) -> Path:
    """일부 Envato ProRes 는 색 트랜스퍼(trc) 태그가 비어 있어 최신 ffmpeg 스케일러가
    'Unsupported input' 으로 거부한다. 비트스트림 메타데이터만 bt709 로 고쳐 복사."""
    fixed = Path(tempfile.mkdtemp(prefix="prores_fix_")) / (src.stem + ".mov")
    subprocess.run([toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-i", str(src),
                    "-map", "0:v:0", "-c:v", "copy", "-bsf:v",
                    "prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                    str(fixed)], check=True)
    return fixed


# 소스에 박힌 자막·로고 잘라내기. [x, y, w, h] = 원본 대비 비율(0~1).
# w == h 로 두면 16:9 원본에서 16:9 가 유지된다(확대 배율 = 1/w).
#  nosub : 하단 자막 띠(아래 ~30%)와 좌상단 채널 로고를 버리고 가운데 위쪽을 확대(1.5배)
#  bottom: 하단 자막만 버림(아래 ~22%), 로고 없는 소스용(1.28배)
CROP_PRESETS = {
    "nosub": [0.17, 0.02, 0.66, 0.66],
    "bottom": [0.11, 0.0, 0.78, 0.78],
}


def _crop_filter(crop) -> str:
    if not crop:
        return ""
    x, y, w, h = CROP_PRESETS[crop] if isinstance(crop, str) else [float(v) for v in crop]
    return "crop=iw*%.4f:ih*%.4f:iw*%.4f:ih*%.4f," % (w, h, x, y)


def _blur_tail(boxes) -> str:
    """변환된 1920x1080 화면에서 [x,y,w,h](비율) 영역만 흐린다 — 크롭으로 못 없앤 박힌 글자
    (예: 화면 중간의 영어 크레딧 문구)가 우리 자막과 겹치지 않게."""
    if not boxes:
        return ""
    parts = []
    for i, (x, y, w, h) in enumerate(boxes):
        X, Y = int(1920 * x) // 2 * 2, int(1080 * y) // 2 * 2
        W, H = int(1920 * w) // 2 * 2, int(1080 * h) // 2 * 2
        src = "" if i == 0 else "[v%d]" % i
        out = "" if i == len(boxes) - 1 else "[v%d]" % (i + 1)
        parts.append("%ssplit[a%d][b%d];[b%d]crop=%d:%d:%d:%d,boxblur=24:3[c%d];[a%d][c%d]overlay=%d:%d%s"
                     % (src, i, i, i, W, H, X, Y, i, i, i, X, Y, out))
    return "," + ";".join(parts)


def normalize(src: Path, dst: Path, start: float = 0.0, dur: float = MAX_SEC, crop=None, blur=None):
    """start 초부터 dur 초만큼 잘라 변환. 롱폼 소스는 앞부분이 인트로·토크인 경우가 많아
    map.json 에서 구간을 지정해 같은 영상에서 장면 여러 개를 뽑아 쓴다.
    crop: 소스에 박힌 자막/로고가 있으면 "nosub"/"bottom" 또는 [x,y,w,h] 비율."""
    if src.suffix.lower() == ".zip":
        src = _unzip_video(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        _encode(src, dst, start, dur, crop, blur)
    except subprocess.CalledProcessError:
        if _vcodec(src) != "prores":
            raise
        _encode(_fix_prores_color(src), dst, start, dur, crop, blur)   # 색 태그 고쳐서 1회 재시도


def _encode(src: Path, dst: Path, start: float = 0.0, dur: float = MAX_SEC, crop=None, blur=None):
    # 영상 트랙만 명시(-map 0:v:0). ProRes .mov 에는 data/timecode 트랙이 붙어 와서
    # 자동 매핑이면 "received no packets" 로 빈 파일이 나올 때가 있다.
    # -ss 를 -i 앞에 두면 키프레임 탐색이라 긴 원본에서도 빠르다.
    cmd = [toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-ss", str(max(0.0, start)), "-i", str(src),
           "-map", "0:v:0", "-t", str(dur), "-an", "-dn", "-sn",
           "-vf", _crop_filter(crop) + "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30"
           + _blur_tail(blur),
           *venc.args("mid"),
           "-movflags", "+faststart", str(dst)]
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError:
        dst.unlink(missing_ok=True)   # 빈/깨진 결과를 남기지 않는다(재실행 시 skip 방지)
        raise


def assign(out_dir: Path):
    sp = out_dir / "scenes.json"
    data = json.loads(sp.read_text(encoding="utf-8"))
    cursor = {}   # clip -> 다음 시작 초
    missing = set()
    for sc in data.get("scenes", []):
        m = sc.get("media", {}) or {}
        clip = m.get("clip")
        if m.get("type") != "footage" or not clip:
            continue
        f = out_dir / "footage" / ("%s.mp4" % clip)
        if not f.is_file() or f.stat().st_size == 0:
            missing.add(clip)
            continue
        cdur = _dur(f)
        a = out_dir / (sc.get("audio") or "")
        sdur = _dur(a) if sc.get("audio") and a.is_file() else float(sc.get("dur_sec", 4.0))
        start = cursor.get(clip, 0.0)
        if start + sdur > cdur - 0.1:          # 남은 길이 부족 → 처음부터
            start = 0.0
        m["src"] = "footage/%s.mp4" % clip
        m["start_sec"] = round(start, 2)
        m.pop("rate", None)
        if sdur > cdur - 0.1:
            # 클립이 씬보다 짧다(편집본 소스는 컷이 짧음) → 느리게 재생해 끝까지 채운다.
            # MIN_RATE 보다 더 느려야 하면 끝에서 멈추므로 경고 → 더 긴 클립으로 바꿀 것.
            rate = max(MIN_RATE, (cdur - 0.1) / sdur)
            m["rate"] = round(rate, 3)
            print("  [슬로모] scene %s: 씬 %.1fs > 클립 %.1fs (%s) → %.2f배속%s"
                  % (sc.get("id"), sdur, cdur, clip, rate,
                     "  ← 부족, 더 긴 클립 권장" if rate * sdur > cdur else ""))
            cursor[clip] = cdur
        else:
            cursor[clip] = start + sdur
        sc["media"] = m
    sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("배정 완료. 사용 클립 %d개%s" % (len(cursor),
          ("  / 파일 없는 클립: " + ", ".join(sorted(missing))) if missing else ""))


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--map", default=None,
                    help='{clip: 원본경로} 또는 {clip: {"src": 경로, "start": 초, "dur": 초}} JSON 파일')
    a = ap.parse_args()
    out = Path(a.out_dir)
    if a.map:
        mp = json.loads(Path(a.map).read_text(encoding="utf-8"))
        for clip, spec in mp.items():
            dst = out / "footage" / ("%s.mp4" % clip)
            if dst.is_file() and dst.stat().st_size > 0:
                print("skip %s" % clip)
                continue
            if isinstance(spec, dict):   # 구간 지정: 롱폼 소스의 특정 장면만 (+선택 crop/blur)
                src, start, dur = spec["src"], float(spec.get("start", 0)), float(spec.get("dur", MAX_SEC))
                crop, blur = spec.get("crop"), spec.get("blur")
            else:
                src, start, dur, crop, blur = spec, 0.0, float(MAX_SEC), None, None
            try:
                normalize(Path(src), dst, start, dur, crop, blur)
                print("ok   %-12s %.1fs  (%s @%.0fs)" % (clip, _dur(dst), Path(src).name, start))
            except Exception as e:
                print("fail %-12s %s" % (clip, str(e)[:150]))
    assign(out)


if __name__ == "__main__":
    _main()
