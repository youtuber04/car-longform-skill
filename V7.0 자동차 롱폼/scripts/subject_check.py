# -*- coding: utf-8 -*-
"""문장 속 차 = 화면 속 차 관문 (2026-10-31, 테슬라 vs 중국차 영상 — YU7 문장에 테슬라 화면 사고).

1) 낡은 모션 검사: 모션 장면 mp4 가 배경 클립(media.bg)보다 오래됐으면 '배경을 바꿨는데 모션은 옛 배경 그대로'다 → 목록 출력, exit 1
   (wb_motion 이 headline·kinetic 관문에 걸려 [중단]되면 아무것도 렌더되지 않아 이런 일이 생긴다)
2) 검수 시트: 내레이션에 차 이름이 나오는 장면마다 완성본(없으면 장면 클립)의 장면 30·60·90% 프레임 + 문장 + 감지한 차 이름
   → OUT/_verify/subject_XX.jpg. Claude 가 한 장씩 보고 '문장 속 차'와 '화면 속 차'가 다르면 그 장면을 고친다.
사용: python subject_check.py "OUT" [--final final.mp4]
"""
import argparse, io, json, re, subprocess, sys, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
CARS = [  # (표시 이름, 정규식) — 필요하면 영상마다 추가
    ("테슬라 모델 Y L", r"모델 ?Y ?L|Model ?Y ?L"), ("테슬라 모델 Y", r"모델 ?Y|Model ?Y"), ("테슬라 모델 3", r"모델 ?3|Model ?3"),
    ("테슬라 모델 X", r"모델 ?X"), ("테슬라 모델 S", r"모델 ?S"), ("테슬라", r"테슬라"),
    ("샤오미 YU7", r"YU7"), ("샤오미 SU7", r"SU7"), ("지커", r"지커"), ("리오토", r"리오토"), ("문계", r"문계"),
    ("즈지에", r"즈지에"), ("샤오펑", r"샤오펑"), ("니오", r"니오"), ("BYD", r"BYD|비야디"), ("덴자", r"덴자"),
    ("아바타", r"아바타"), ("현대", r"현대|아이오닉|그랜저|쏘나타"), ("기아", r"기아|EV\d"), ("제네시스", r"제네시스"),
    ("렉서스", r"렉서스"), ("BMW", r"BMW|i[X]?\d"), ("벤츠", r"벤츠|메르세데스"), ("폴스타", r"폴스타"),
]
def cars_in(t):
    out = []
    for name, pat in CARS:
        if re.search(pat, t) and not any(name in o or o in name for o in out): out.append(name)
    return out
def frame(src, t, w=256, h=144):
    b = subprocess.run([FF, "-v", "error", "-ss", "%.2f" % t, "-i", str(src), "-frames:v", "1", "-vf", "scale=%d:%d" % (w, h),
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    try: return Image.open(io.BytesIO(b)).convert("RGB")
    except Exception: return Image.new("RGB", (w, h))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--final", default="final.mp4"); a = ap.parse_args()
    OUT = Path(a.out).resolve(); D = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    stale = []
    for s in D:
        m = s.get("media") or {}
        if m.get("type") == "motion" and m.get("bg"):
            mp = OUT / (m.get("src") or "media/%02d_motion.mp4" % s["id"]); bp = OUT / m["bg"]
            if not mp.is_file() or (bp.is_file() and mp.stat().st_mtime < bp.stat().st_mtime): stale.append(s["id"])
    print("낡은 모션(배경보다 오래됨) %d개: %s" % (len(stale), stale))
    fin = OUT / a.final; t = 0.0; cells = []
    font = ImageFont.truetype(r"C:/Windows/Fonts/malgun.ttf", 15)
    for s in D:
        d = s.get("dur_sec") or 0
        if not d and s.get("audio"):
            with wave.open(str(OUT / s["audio"])) as w: d = w.getnframes() / w.getframerate()
        cs = cars_in(s.get("narration", ""))
        if cs:
            src, base = (fin, t) if fin.is_file() else (OUT / (s["media"].get("src") or ""), 0.0)
            c = Image.new("RGB", (3 * 258, 144 + 40), "white")
            for j, r in enumerate((0.3, 0.6, 0.9)): c.paste(frame(src, base + d * r), (j * 258, 0))
            dr = ImageDraw.Draw(c)
            dr.text((2, 145), "%d  %s" % (s["id"], s["narration"][:42]), fill="black", font=font)
            dr.text((2, 163), "문장 속 차: " + ", ".join(cs), fill=(220, 30, 30), font=font)
            cells.append(c)
        t += d
    (OUT / "_verify").mkdir(exist_ok=True)
    per = 24
    for k in range(0, len(cells), per):
        sh = Image.new("RGB", (3 * (3 * 258 + 10), 8 * 188), "white")
        for i, c in enumerate(cells[k:k + per]): sh.paste(c, ((i % 3) * (3 * 258 + 10), (i // 3) * 188))
        sh.save(OUT / "_verify" / ("subject_%02d.jpg" % (k // per)), quality=82)
    print("차 이름 나오는 장면 %d개 → _verify/subject_*.jpg %d장 (한 장씩 눈으로 확인)" % (len(cells), (len(cells) + per - 1) // per))
    sys.exit(1 if stale else 0)
if __name__ == "__main__":
    main()
