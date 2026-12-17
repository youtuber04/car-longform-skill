# -*- coding: utf-8 -*-
"""실험 원본 소리 구간 끼우기(ffmpeg 조립용) — 사용자 지시 2026-11-01.
실험 영상이 무음 화면으로만 나오면 밋밋하다 → 내레이션을 잠깐 멈추고 원본 실험 영상의 충돌·통과 장면을
'원본 소리 그대로' 길게 틀어 준다(성공한 차 먼저, 실패한 차들은 연달아 쿵쿵 짧게).

입력: OUT/_nat.json
  [{"after": 문장장면id, "clips": [["유튜브ID", 시작초, 끝초, "왼쪽 위 라벨(차 이름 · 결과)"], ...]}, ...]
결과: footage/nat_NN.mp4(1080p 무음) + audio/nat_NN.wav(원본 소리, 음량 맞춤) →
      scenes.json 의 해당 문장 뒤에 natsound 장면(id 9000+NN, narration "", label)을 끼운다.
      다시 돌리면 기존 natsound 장면을 빼고 새로 끼운다(클립은 있으면 재사용, --redo 면 다시 받음).
      assemble_ffmpeg.py 는 natsound 장면에 자막 대신 라벨만 띄운다.
python test_sound_breaks.py OUT [--redo]
※ 시각은 time_grid.py 격자로 눈으로 확인해 정한다. 바로 앞 문장 화면과 같은 구간이면 앞 문장 화면을 다른 구간으로 옮긴다
  (같은 장면이 두 번 나오면 반복). 라벨의 차 이름은 화면에서 확인된 것만 — 애매하면 차 이름 없이 장면 이름만.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264
import json, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from toolpaths import ffmpeg as _ff; FF = _ff() or "ffmpeg"
except Exception:
    FF = "ffmpeg"
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
OUT = Path(sys.argv[1]).resolve(); REDO = "--redo" in sys.argv
NAT = json.loads((OUT / "_nat.json").read_text(encoding="utf-8"))
SCF = OUT / "scenes.json"; D = json.loads(SCF.read_text(encoding="utf-8"))
tmp = OUT / "_natdl"; tmp.mkdir(exist_ok=True)
FFDIR = str(Path(FF).parent) if Path(FF).is_file() else None
LUFS = -18   # 내레이션보다 살짝 크게(충돌음이 살도록). 최종 -14 LUFS 보정은 assemble 이 한다

jobs = []
for b in NAT:
    for c in b["clips"]:
        jobs.append((len(jobs) + 1, b["after"], c))


def job(j):
    n, after, (v, a, e, label, *opt) = j
    # 선택 5번째: {"crop": "crop=960:540:420:130", "vend": 원본 기준 화면 끝초(그 뒤는 마지막 프레임 유지)} — 방송 로고·자막·수어 밀어내기(2026-12-08 SBS)
    o = opt[0] if opt else {}
    vf = OUT / "footage" / ("nat_%02d.mp4" % n); af = OUT / "audio" / ("nat_%02d.wav" % n)
    if vf.is_file() and af.is_file() and not REDO:
        return n, "재사용"
    raw = tmp / ("raw%02d.mp4" % n)
    for _ in range(3):
        raw.unlink(missing_ok=True)
        cmd = [sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "-f",
               "bv*[height<=1080][vcodec^=avc1]+ba/bv*[height<=1080]+ba/b",
               "--download-sections", "*%.2f-%.2f" % (max(0, a - 0.3), e + 0.6), "--force-keyframes-at-cuts",
               "--merge-output-format", "mp4", "-o", str(raw), "https://youtu.be/" + v]
        if FFDIR: cmd[5:5] = ["--ffmpeg-location", FFDIR]
        subprocess.run(cmd, capture_output=True)
        if raw.is_file(): break
    if not raw.is_file(): return n, "다운 실패"
    ss = "%.2f" % (0.3 if a >= 0.3 else 0); d = e - a
    vd = min(d + 0.45, o["vend"] - a) if o.get("vend") else d + 0.45
    pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % (d + 0.45 - vd) if vd < d + 0.45 else ""
    subprocess.run([FF, "-v", "error", "-y", "-ss", ss, "-t", "%.3f" % vd, "-i", str(raw), "-an",
                    "-vf", (o["crop"] + "," if o.get("crop") else "") + "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,setsar=1" + pad,
                    *venc.args("mid"), str(vf)])
    subprocess.run([FF, "-v", "error", "-y", "-ss", ss, "-i", str(raw), "-t", "%.3f" % d, "-vn",
                    "-af", "loudnorm=I=%d:TP=-2:LRA=15,afade=t=in:d=0.15,afade=t=out:st=%.3f:d=0.35" % (LUFS, max(0, d - 0.35)),
                    "-ar", "24000", "-ac", "1", str(af)])
    raw.unlink(missing_ok=True)
    return n, "ok" if af.is_file() and vf.is_file() else "변환 실패"


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(job, jobs))
bad = [r for r in res if r[1] not in ("ok", "재사용")]
print("현장음 클립", len(res), "실패", bad)
if bad: sys.exit(1)

# 원본 말소리의 한국어 자막(사용자 지시 2026-11-01 — 시청자는 중국어를 모른다):
#   OUT/_nat_ko.json {"nat_NN": [[시작초, 끝초, "한국어"], ...]}  (클립 기준 시각)
#   만드는 법: audio/nat_*.wav 를 faster-whisper large-v3(language=원어)로 받아쓰고 → 문장부호로 나눠 시각 배분 →
#   Claude 가 직접 자연스러운 한국어로 번역(30자 안팎). 받아쓰기 환각("请不吝点赞 订阅…" 같은 구독 문구)은 버린다.
#   클립 시각을 바꾸면(_nat.json) 받아쓰기·번역도 다시 한다.
KOF = OUT / "_nat_ko.json"
KO = json.loads(KOF.read_text(encoding="utf-8")) if KOF.is_file() else {}
base = [s for s in D["scenes"] if not s.get("natsound")]
ins = {}
for n, after, (v, a, e, label, *_o) in jobs:
    ins.setdefault(after, []).append({"id": 9000 + n, "part": "N", "narration": "", "natsound": True, "label": label,
                                       "source": {"video": v, "start": a, "end": e},
                                       "media": {"type": "footage", "src": "footage/nat_%02d.mp4" % n, "start_sec": 0},
                                       "audio": "audio/nat_%02d.wav" % n, "dur_sec": round(e - a, 2), "sfx": [],
                                       "subs": [[x, min(y, e - a - 0.05), t] for x, y, t in KO.get("nat_%02d" % n, []) if x < e - a]})
out = list(ins.pop(0, []))   # after=0 → 영상 맨 앞(후킹 원본 소리, 2026-11-22)
for s in base:
    out.append(s)
    out.extend(ins.pop(s["id"], []))
if ins: print("[경고] 이 문장 id 가 없어 못 끼움:", list(ins))
D["scenes"] = out
SCF.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
print("끼운 현장음 %d곳 · %d클립 · 총 %.0f초 · 한국어 자막 %d줄" % (len(NAT), len(jobs), sum(c[2] - c[1] for _, _, c in jobs),
      sum(len(x.get("subs", [])) for x in out if x.get("natsound"))))
