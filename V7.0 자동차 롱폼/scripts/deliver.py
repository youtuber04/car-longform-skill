# -*- coding: utf-8 -*-
"""완성 직후 정리: OUT/완성본영상/<제목>.mp4(마스터링본) + <제목>_휴대폰용.mp4(30MB 이하) 를 만들고
OUT/썸네일 · OUT/제목,영상,해시태그 폴더를 준비한다(글·썸네일 내용은 Claude 가 채운다).
실행: python deliver.py <OUT> <마스터링.mp4> [--name 파일이름] [--phone-mb 30]"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolpaths

ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("master"); ap.add_argument("--name"); ap.add_argument("--phone-mb", type=float, default=29.0)
a = ap.parse_args()
OUT = Path(a.out_dir).resolve(); M = Path(a.master).resolve()
title = a.name or json.loads((OUT / "scenes.json").read_text(encoding="utf-8")).get("title", OUT.name)
name = re.sub(r'[\/:*?"<>|]', "", title).strip()[:60] or OUT.name
for d in ("완성본영상", "썸네일", "제목,영상,해시태그"):
    (OUT / d).mkdir(exist_ok=True)
dst = OUT / "완성본영상" / ("%s.mp4" % name)
shutil.copy2(M, dst)
dur = float(subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(M)],
                           capture_output=True, text=True).stdout)
# 2026-11-05: 휴대폰용 소리를 48kbps 로 누르면 목소리가 깨져 들린다(사용자 지적) → 128kbps·48kHz 고정.
# 30MB 에 맞추려면 화면 비트레이트가 너무 낮아질 때는 1부·2부… 로 나눈다(한 파일 30MB 이하 유지).
abr = 128
parts = 1
while (a.phone_mb * 8 * 1024 / (dur / parts) - abr - 6) < 200 and parts < 6:
    parts += 1
seg = dur / parts
vbr = int(a.phone_mb * 8 * 1024 / seg - abr - 6)
ff = toolpaths.ffmpeg(); tmp = OUT / "_phone_2pass"
for old in (OUT / "완성본영상").glob("%s_휴대폰용*.mp4" % name):
    old.unlink()
phones = []
for k in range(parts):
    phone = OUT / "완성본영상" / (("%s_휴대폰용.mp4" % name) if parts == 1 else ("%s_휴대폰용_%d부.mp4" % (name, k + 1)))
    rng = ["-ss", "%.2f" % (k * seg), "-t", "%.2f" % seg] if parts > 1 else []
    common = ["-vf", "scale=854:-2", "-c:v", "libx264", "-b:v", "%dk" % vbr, "-preset", "medium"]
    subprocess.run([ff, "-v", "error", "-y"] + rng + ["-i", str(M)] + common + ["-pass", "1", "-passlogfile", str(tmp), "-an", "-f", "mp4", "NUL"], check=True)
    subprocess.run([ff, "-v", "error", "-y"] + rng + ["-i", str(M)] + common + ["-pass", "2", "-passlogfile", str(tmp), "-c:a", "aac", "-b:a", "%dk" % abr,
                   "-ar", "48000", "-movflags", "+faststart", str(phone)], check=True)
    phones.append(phone)
    for f in OUT.glob("_phone_2pass*"):
        f.unlink()
print("완성본:", dst, "%.0fMB" % (dst.stat().st_size / 1e6))
for phone in phones:
    print("휴대폰용:", phone, "%.1fMB" % (phone.stat().st_size / 1e6))
