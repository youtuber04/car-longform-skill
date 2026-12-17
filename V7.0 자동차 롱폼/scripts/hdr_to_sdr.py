# -*- coding: utf-8 -*-
"""HDR(HLG·PQ) 장면 영상 → SDR(bt709) 변환 (2026-11-13 사이버캡 영상 '회색 모션' 사고).

왜: 아이폰 등 HDR(HLG, bt2020) 소스를 모션 배경(footage/mbg_NNN.mp4)으로 깔면 HyperFrames 가
모션 전체를 HDR 로 렌더한다. HLG 는 흰색을 75% 신호로 기록하므로 일반 화면에서 보면
흰 카드가 회색(약 192)으로, 배경은 뿌옇게 나온다. 일반 장면(sNNN.mp4)도 같은 이유로 물빠져 보인다.

하는 일: footage/*.mp4 중 HDR 을 찾아 zscale+tonemap(hable)으로 bt709 SDR 로 바꾼다(원본은 footage/_hdr_orig/).
mbg_NNN 을 바꿨으면 그 모션(media/NN_motion.mp4)을 지우고 NN 을 _redo_motion.txt 에 보태 다시 렌더되게 한다.

사용: python hdr_to_sdr.py "OUT"   (build.py render 직후, 모션 렌더 전에)
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FP = str(Path.home() / "ffmpeg/bin/ffprobe.exe")
VF = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
      "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def is_hdr(f: Path) -> bool:
    r = subprocess.run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                        "-of", "default=nw=1:nk=1", str(f)], capture_output=True, text=True)
    return any(k in r.stdout for k in ("arib-std-b67", "smpte2084"))


def main(out: Path):
    fd = out / "footage"
    bak = fd / "_hdr_orig"
    redo = []
    n = 0
    for f in sorted(fd.glob("*.mp4")):
        if not is_hdr(f):
            continue
        bak.mkdir(exist_ok=True)
        b = bak / f.name
        # HDR 로 남아 있는 파일 = 방금 새로 만든 클립(변환본은 SDR) → 항상 새 것으로 보관본을 바꾼다
        # (2026-11-22 GLC: 보관본이 있으면 옛 클립으로 다시 변환해 고친 클립(확대·교체)이 되돌아가던 버그)
        if b.exists():
            b.unlink()
        shutil.move(str(f), b)
        tmp = f.with_suffix(".sdr.mp4")
        cmd = [FF, "-v", "error", "-y", "-i", str(b), "-vf", VF, "-c:v", "libx264", "-crf", "16", "-preset", "fast",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-an", str(tmp)]
        if subprocess.run(cmd).returncode != 0 or not tmp.is_file():
            shutil.copy2(b, f)
            print("  [실패] %s — 원본 유지" % f.name)
            continue
        tmp.replace(f)
        n += 1
        print("  HDR→SDR %s" % f.name)
        m = re.fullmatch(r"mbg_(\d+)\.mp4", f.name)
        if m:
            sid = int(m.group(1))
            mo = out / "media" / ("%02d_motion.mp4" % sid)
            if mo.exists():
                mo.unlink()
            redo.append(str(sid))
    if redo:
        rp = out / "_redo_motion.txt"
        old = [x for x in re.split(r"[,\s]+", rp.read_text(encoding="utf-8")) if x] if rp.exists() else []
        ids = sorted(set(old + redo), key=int)
        rp.write_text(",".join(ids), encoding="utf-8")
    print("HDR→SDR %d개 변환%s" % (n, (" · 모션 다시 렌더: " + ",".join(redo)) if redo else ""))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
