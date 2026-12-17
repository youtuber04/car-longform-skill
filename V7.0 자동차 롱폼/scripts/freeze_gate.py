# -*- coding: utf-8 -*-
"""변환된 footage 클립(실제 화면에 들어갈 그림)에서 '1초 이상 거의 안 움직이는' 구간을 찾는다.
프레임 차이(YDIF, 5fps) < TH 가 1.0초 이상 이어지면 정지 → 원본 시각으로 바꿔 _ydif_bad.json 에 쌓고 그 클립 키를 출력.
  OUT_DIR=<OUT> python freeze_gate.py            # map.json 의 모든 실사 클립 검사(이미지 클립 제외)
  OUT_DIR=<OUT> python freeze_gate.py final.mp4  # 완성본 전체 검사(정지 구간 시각만 출력)
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(os.environ.get("OUT_DIR") or Path.cwd()).resolve()
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
TH, MIN, FPS = 1.2, 1.0, 5


def ydif(path):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(path), "-an", "-vf",
                        "fps=%d,scale=480:-2,signalstats,metadata=print:key=lavfi.signalstats.YDIF" % FPS, "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    v = [float(x) for x in re.findall(r"YDIF=([\d.]+)", r.stderr)]
    runs, st = [], None
    for i, y in enumerate(v[1:], start=1):
        if y < TH:
            st = i if st is None else st
        else:
            if st is not None and (i - st) / FPS >= MIN:
                runs.append((st / FPS, i / FPS))
            st = None
    if st is not None and (len(v) - st) / FPS >= MIN:
        runs.append((st / FPS, len(v) / FPS))
    return runs


if len(sys.argv) > 1:
    for a, b in ydif(sys.argv[1]):
        print("정지 %d:%05.2f ~ %d:%05.2f (%.1fs)" % (a // 60, a % 60, b // 60, b % 60, b - a))
    sys.exit()
mp = json.loads((OUT / "map.json").read_text(encoding="utf-8"))
dbp = OUT / "_ydif_bad.json"
db = json.loads(dbp.read_text(encoding="utf-8")) if dbp.is_file() else {}
items = [(k, c) for k, c in mp.items() if not c.get("image")]


def one(kc):
    k, c = kc
    return k, c, ydif(OUT / "footage" / ("%s.mp4" % k))


bad = []
with ThreadPoolExecutor(6) as ex:
    for k, c, runs in ex.map(one, items):
        if runs:
            bad.append(k)
            for a, b in runs:
                db.setdefault(c["src"], []).append([round(c["start"] + a - 0.3, 2), round(c["start"] + b + 0.3, 2)])
dbp.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
print("정지 클립 %d개: %s" % (len(bad), " ".join(sorted(bad))))
