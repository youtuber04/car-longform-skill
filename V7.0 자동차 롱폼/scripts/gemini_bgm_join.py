# -*- coding: utf-8 -*-
"""python _bgm_join.py <출력.mp3> <조각1.txt> <조각2.txt> ... → 브라우저 도구 결과(JSON) 속 B64START..B64END 를 이어 붙여 저장"""
import base64, re, sys, subprocess
from pathlib import Path
data = b""
for f in sys.argv[2:]:
    t = Path(f).read_text(encoding="utf-8")
    m = re.search(r"B64START([A-Za-z0-9+/=]+)B64END", t)
    data += base64.b64decode(m.group(1))
Path(sys.argv[1]).write_bytes(data)
d = subprocess.run([str(Path.home() / "ffmpeg/bin/ffprobe.exe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", sys.argv[1]], capture_output=True, text=True).stdout.strip()
print(sys.argv[1], len(data), "bytes", d, "s")
