# -*- coding: utf-8 -*-
"""그래프 장면 효과음(sfx_calm 뒤): 막대가 자라기 시작할 때 틱 1번(wbars 와 같은 소리) + 줄이 나타날 때마다 작은 클릭(list 와 같은 소리)"""
import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
LIB = Path.home() / ".claude/skills/sound-effects/sfx"
D = OUT / "sfx_calm"; D.mkdir(exist_ok=True)
for name, src in (("chart_tick.wav", "tick/fs721514.ogg"), ("chart_click.wav", "click/kenney-interface-select-002.ogg")):
    if not (D / name).is_file():
        subprocess.run([FF, "-v", "error", "-y", "-i", str(LIB / src), "-ac", "1", "-ar", "24000", str(D / name)], check=True)
d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
charts = json.loads((OUT / "scenes_script.json").read_text(encoding="utf-8"))["charts"]
import wave
def wd(sc):
    w = wave.open(str(OUT / sc["audio"])); x = w.getnframes() / w.getframerate(); w.close(); return x
def cname(sc):
    src = (sc.get("media") or {}).get("src", "")
    return Path(src).stem.rsplit("_", 1)[0] if src.startswith("charts/") else None
sc = d["scenes"]; n = 0; i = 0
for x in sc:
    x["sfx"] = [e for e in (x.get("sfx") or []) if e.get("kind") != "chart"]
while i < len(sc):
    name = cname(sc[i])
    if not name:
        i += 1; continue
    j = i
    while j < len(sc) and cname(sc[j]) == name:
        j += 1
    tot = sum(wd(x) for x in sc[i:j]) + 0.4; rows = len(charts[name]["rows"])
    gap = min(0.28, max(0.12, (tot * 0.45) / rows))   # charts.py 와 같은 등장 간격
    sc[i]["sfx"].append({"src": "sfx_calm/chart_tick.wav", "at": 0.5, "volume": 0.26, "kind": "chart"})
    for k in range(1, rows):
        sc[i]["sfx"].append({"src": "sfx_calm/chart_click.wav", "at": round(0.5 + k * gap, 3), "volume": 0.12, "kind": "chart"})
    n += 1; i = j
(OUT / "scenes.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("그래프 효과음 %d묶음" % n)
