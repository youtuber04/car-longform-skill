# -*- coding: utf-8 -*-
"""TTS 하이톤 문장만 자동 재녹음(2026-11-22 사용자 지시: "TTS 하이톤만 수정해").
  python voice_tone_fix.py OUT [--tries 6] [--only 3,5]
1) 기준 = 처음 녹음의 영상 전체 톤(F0) 중앙값. 처음 한 번 OUT/_voice_tone_base.json 에 고정(다시 만든 문장 때문에 기준이 움직이지 않게).
2) **하이톤만** 고친다: 기준보다 +2반음 넘게 높은 문장. 빠르기·고음 튐은 건드리지 않는다.
3) 같은 엔진·같은 목소리(kie 구글 TTS Lite Charon), **추가 지시 없이** 최대 6번 다시 뽑아 기준 ±2반음 안에 든 판을 채택
   (너무 낮게 나온 판도 버린다 — 다른 문장과 목소리가 달라지면 안 됨). 끝까지 안 되면 기준에 가장 가까운 판.
4) audio/_pre_tone/ 에 원본이 있는데 원본이 하이톤이 아니었던 문장(예전 판 도구가 바꾼 것)은 원본으로 되돌린다.
⚠ 2026-11-22: '차분하고 낮게' 지시를 붙였더니 다시 만든 문장만 3.6반음 낮고 18% 느려졌다 → 지시 금지.
끝나면 바뀐 문장 id 를 _tone_changed.txt 에 쓴다(그 장면부터 다시 조립)."""
import json, math, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "engines"))
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import voice_tone_check as VC  # noqa: E402
import engine_kie as E  # noqa: E402

OUT = Path(sys.argv[1]).resolve()
TRIES = int(sys.argv[sys.argv.index("--tries") + 1]) if "--tries" in sys.argv else 6
ONLY = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")} if "--only" in sys.argv else None
HI = 2.0
st = lambda a, b: 12 * math.log2(a / b) if a and b else 0

basef = OUT / "_voice_tone_base.json"
if basef.is_file():
    F0 = json.loads(basef.read_text(encoding="utf-8"))["f0"]
else:
    F0, RATE, _ = VC.check(OUT, quiet=True)
    basef.write_text(json.dumps({"f0": F0, "rate": RATE}), encoding="utf-8")
d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
byid = {s["id"]: s for s in d["scenes"]}
PRE = OUT / "audio" / "_pre_tone"; PRE.mkdir(parents=True, exist_ok=True)
changed = set()

# 4) 원본이 하이톤이 아니었는데 바뀐 문장 → 원본으로 되돌리기
restored = 0
for s in d["scenes"]:
    if not s.get("audio"):
        continue
    p = OUT / s["audio"]; keep = PRE / p.name
    if keep.is_file():
        f0o = VC.measure(keep)[0]
        if st(f0o, F0) <= HI:
            shutil.copy2(keep, p); restored += 1
        else:
            changed.add(s["id"])
print("원래 하이톤이 아니던 문장 %d개 원본으로 되돌림" % restored, flush=True)

targets = []
for s in d["scenes"]:
    if s.get("natsound") or not s.get("audio") or (ONLY and s["id"] not in ONLY):
        continue
    f0 = VC.measure(OUT / s["audio"])[0]
    dev = st(f0, F0)
    if dev > HI or (s["id"] in changed and dev < -HI) or ONLY:
        targets.append((s, abs(dev)))
print("기준 톤 %.0fHz(고정) · 다시 만들 하이톤 문장 %d개" % (F0, len(targets)), flush=True)
voice = d.get("voice") or "Charon"
left = []
for s, d0 in targets:
    p = OUT / s["audio"]; keep = PRE / p.name
    if not keep.exists():
        shutil.copy2(p, keep)
    best, best_b = None, max(0, d0 - HI)
    for k in range(TRIES):
        tmp = p.with_suffix(".tone%d.wav" % k)
        try:
            E.tts(s["narration"], tmp, voice=voice, verbose=False)
        except Exception as e:
            print("  [오류]", s["id"], e); continue
        bb = max(0, abs(st(VC.measure(tmp)[0], F0)) - HI)
        if best is None or bb < best_b:
            if best:
                best.unlink(missing_ok=True)
            best, best_b = tmp, bb
        else:
            tmp.unlink(missing_ok=True)
        if bb == 0:
            break
    if best is not None and best_b < max(0, d0 - HI) + 1e-9:
        best.replace(p); changed.add(s["id"])
    elif best is not None:
        best.unlink(missing_ok=True)
    if best_b > 0:
        left.append(s["id"])
    print("  %s 하이톤 +%.1f반음 → %s %s" % (s["id"], d0, "기준 안" if best_b == 0 else "가장 가까운 판(%.1f 초과)" % best_b, s["narration"][:30]), flush=True)
for f in (OUT / "audio").glob("*.tone*.wav*"):
    f.unlink(missing_ok=True)
(OUT / "_tone_changed.txt").write_text(",".join(map(str, sorted(changed))), encoding="utf-8")
print("끝 · 하이톤 고친 문장 %d개 · 아직 기준 밖 %d개 %s" % (len(changed), len(left), left[:20]))
