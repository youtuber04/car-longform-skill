# -*- coding: utf-8 -*-
"""scenes.json 전체 문장 → 돈벌자 서버 구글 TTS Charon (사용자 확정 2026-12-20).
숫자·영어는 _vox/kn.py + _kn_extra.json 으로 한글 읽기로 바꿔 보내고, 자막(narration)은 원문 그대로.
python _google_tts.py [--only 3,5]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT / "_vox"))
from kn import kn  # noqa: E402

S = os.path.expanduser("~/.claude/skills/팡피디-V3.0-영상제작-자동화(정보,뉴스,이슈)-유튜브업로드")
EX = json.loads((OUT / "_kn_extra.json").read_text(encoding="utf-8")) if (OUT / "_kn_extra.json").is_file() else {}
sc = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))["scenes"]
only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")} if "--only" in sys.argv else None


def one(s):
    if only and s["id"] not in only:
        return s["id"], "건너뜀"
    dst = OUT / s["audio"]
    r = subprocess.run([sys.executable, "scripts/site_tts.py", kn(s["narration"], EX), str(dst), "--kind", "issue", "--voice", "Charon"],
                       cwd=S, capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
    ok = r.returncode == 0 and dst.is_file() and dst.stat().st_size > 2000
    return s["id"], "OK" if ok else ("실패 " + (r.stderr or r.stdout)[-200:])


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, sc))
bad = [x for x in res if not x[1].startswith(("OK", "건너뜀"))]
for b in bad:
    print(b)
print("구글 Charon 녹음 %d문장 · 실패 %d" % (sum(1 for x in res if x[1] == "OK"), len(bad)))
