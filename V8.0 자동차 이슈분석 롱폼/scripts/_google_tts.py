# -*- coding: utf-8 -*-
"""홈페이지(돈벌자) 서버 구글 TTS Charon 으로 scenes.json 전 문장 녹음 → audio/NN.wav (44.1kHz 모노).
연결 값은 V6.2 쿠팡 폴더 .env 의 PANGLINK_MEMBER_KEY 를 site_tts.py 가 읽는다(값 출력 금지).
숫자·영어는 kn() 한글 읽기로 바꿔 보내고 자막(narration)은 원문 그대로."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parent
V62 = Path(r"C:\Users\mycom\Desktop\클로드 폴더\팡피디 V6.2 쿠팡파트너스 숏폼 클로드 영상 유튜브 업로드 자동화\scripts")
sys.path.insert(0, str(V62)); sys.path.insert(0, str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/scripts/vox"))
os.chdir(V62.parent)
import site_tts  # noqa: E402
from kn import kn  # noqa: E402
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
EX = json.loads((OUT / "_kn_extra.json").read_text(encoding="utf-8"))
D = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
(OUT / "audio").mkdir(exist_ok=True); tmp = OUT / "audio" / "_mp3"; tmp.mkdir(exist_ok=True)
only = {int(x) for x in sys.argv[1].split(",")} if len(sys.argv) > 1 else None
log = []


def one(s):
    wav = OUT / s["audio"]
    if wav.is_file() and not only:
        return
    if only and s["id"] not in only:
        return
    text = kn(s["narration"], EX)
    mp3 = tmp / ("%02d.mp3" % s["id"])
    site_tts.tts(text, str(mp3), voice="Charon", verbose=False)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)], check=True)
    log.append({"id": s["id"], "text": text})
    print("✓", s["id"], text[:30], flush=True)


with ThreadPoolExecutor(2) as ex:
    list(ex.map(one, D["scenes"]))
(OUT / "_tts_log.json").write_text(json.dumps(sorted(log, key=lambda x: x["id"]), ensure_ascii=False, indent=1), encoding="utf-8")
print("녹음 완료", len(log), "문장 / 전체", len(list((OUT / "audio").glob("*.wav"))))
