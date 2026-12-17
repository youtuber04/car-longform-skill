# -*- coding: utf-8 -*-
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parents[1]; SRC = OUT / "source"; SRC.mkdir(exist_ok=True)
items = [l.split() for l in open(sys.argv[1], encoding="utf-8") if l.strip() and not l.startswith("#")]
def dl(it):
    k, vid = it[0], it[1]; dst = SRC / ("%s__%s.mp4" % (k, vid))
    if dst.is_file(): return
    subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]", "--remux-video", "mp4",
                    "-o", str(dst.with_suffix(".%(ext)s")), "--", vid], capture_output=True)
    print(k, vid, "OK" if dst.is_file() else "실패", flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(dl, items))
print("소스", len(list(SRC.glob("*.mp4"))))
