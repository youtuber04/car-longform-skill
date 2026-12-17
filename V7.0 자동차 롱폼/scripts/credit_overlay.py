# -*- coding: utf-8 -*-
"""완성본 오른쪽 위에 장면별 소스 채널 '@아이디'를 흰 글자로 얹는다 (사용자 지시 2026-11-22).
python credit_overlay.py OUT [--extra "185:@a" ...]
입력: OUT/final.mp4, scenes.json(조립 순서), _asm/filelist.txt(파일명 끝 숫자=프레임 수), _plan.json, _nat.json, _search/handles.json
출력: OUT/final_credit.mp4  (분할 화면 등 두 소스 장면은 _credit_extra.json {"장면id": "@a · @b"})
"""
import json, re, subprocess, sys
from pathlib import Path
OUT = Path(sys.argv[1]); FPS = 30
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
sc = json.load(open(OUT / "scenes.json", encoding="utf-8"))["scenes"]
fl = [l.strip() for l in open(OUT / "_asm/filelist.txt", encoding="utf-8") if l.startswith("file")]
assert len(fl) == len(sc), (len(fl), len(sc))
frames = [int(re.search(r"_(\d+)\.mp4'$", l).group(1)) for l in fl]
P = json.load(open(OUT / "_plan.json", encoding="utf-8"))
H = json.load(open(OUT / "_search/handles.json", encoding="utf-8"))
NAT = json.load(open(OUT / "_nat.json", encoding="utf-8")) if (OUT / "_nat.json").is_file() else []
natv = [c[0] for b in NAT for c in b["clips"]]
EX = json.load(open(OUT / "_credit_extra.json", encoding="utf-8")) if (OUT / "_credit_extra.json").is_file() else {}
segs, t = [], 0.0
for s, fr in zip(sc, frames):
    d = fr / FPS; txt = None
    if str(s["id"]) in EX:
        txt = EX[str(s["id"])]
    elif s.get("natsound"):
        v = natv[s["id"] - 9001]; txt = H.get("nat__" + v) or H.get("fsd15__" + v)
    else:
        c = (P.get(str(s["id"])) or {}).get("clip") or {}
        if c.get("src"): txt = H.get(c["src"])
    if txt and txt.startswith("@"):
        txt = "출처 " + txt
        if segs and segs[-1][2] == txt and abs(segs[-1][1] - t) < 0.05:
            segs[-1][1] = t + d
        else:
            segs.append([t, t + d, txt])
    t += d
font = "E\\:/fonts/pb.otf"
fs = []
for a, b, x in segs:
    x = x.replace(":", "\\:").replace("'", "")
    fs.append("drawtext=fontfile='%s':text='%s':fontsize=34:fontcolor=white:borderw=3:bordercolor=black@0.55:"
              "x=w-tw-48:y=40:enable='between(t,%.3f,%.3f)'" % (font, x, a, b - 0.02))
(OUT / "_credit_filter.txt").write_text(",\n".join(fs), encoding="utf-8")
print("구간", len(segs), "총", round(t, 1), "초")
r = subprocess.run([FF, "-v", "error", "-y", "-i", str(OUT / "final.mp4"), "-/filter:v", str(OUT / "_credit_filter.txt"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
                    "-movflags", "+faststart", str(OUT / "final_credit.mp4")])
print("완료" if r.returncode == 0 else "실패")
