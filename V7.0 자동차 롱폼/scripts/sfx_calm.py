# -*- coding: utf-8 -*-
"""차분하고 고급스러운 효과음 배치 (2026-10-25 사용자 지시, 차량 리뷰 V2.3).

시청자는 자기 전 조용한 방에서 본다 → 높거나 날카롭거나 긴 소리는 이탈 원인.
규칙
- 아이폰 알림처럼 **짧고(0.1초 이하) 낮은(주파수 중심 3kHz 이하)** 소리만. 바람소리(whoosh)·라이저(riser)·
  글리치(glitch)·maximize·pluck(8kHz+)·tick-001(10kHz)·impact·ding 은 **절대 금지**.
- **같은 모션 종류 = 항상 같은 소리**(정신없지 않게). 챕터 카드(PART n)는 모두 같은 한 소리.
- **모든 모션 장면에 최소 1개**(효과음 없는 모션 금지).
- 소리 타이밍은 wb_audio.py 가 애니메이션에 맞춰 넣은 첫 시각(at)을 그대로 쓴다.
사용: python sfx_calm.py <OUT>   (wb_audio.py 다음에 실행 — 소리만 교체·보충)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
LIB = Path.home() / ".claude/skills/sound-effects/sfx"
DST = OUT / "sfx_calm"
DST.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolpaths  # noqa: E402

FF = toolpaths.ffmpeg() or "ffmpeg"

# 종류 → (소리 파일, 볼륨). 사용자가 마음에 들어한 소리(13:39, headline) = kenney-interface-select-001
PALETTE = {
    "headline": ("click/kenney-interface-select-001.ogg", 0.32),   # 3.0kHz 0.02s — 사용자 승인 소리
    "chapter": ("pop/kenney-interface-drop-002.ogg", 0.34),        # 0.8kHz 0.05s — PART 챕터 카드 전부 동일
    "type3d": ("pop/fs-824189-pop-in-sfx.ogg", 0.30),              # 1.4kHz 0.03s
    "kinetic": ("pop/fs-824189-pop-in-sfx.ogg", 0.30),
    "list": ("click/kenney-interface-select-002.ogg", 0.20),       # 2.5kHz — 항목마다 작게
    "counter": ("pop/fs527522.ogg", 0.30),                         # 1.2kHz — 숫자 착지 1번
    "stat3d": ("pop/fs527522.ogg", 0.30),
    "quote": ("pop/fs-467951-ui-button-click.ogg", 0.30),          # 1.5kHz
    "duo3d": ("pop/fs323738.ogg", 0.30),                           # 1.7kHz
    "wbars": ("tick/fs721514.ogg", 0.28),                          # 1.4kHz — 막대 시작 1번
    # 럭스 6종(2026-10-26): 비슷한 기존 종류와 같은 소리로 통일
    "bignum": ("pop/fs527522.ogg", 0.30), "ring": ("pop/fs527522.ogg", 0.30),
    "rank": ("click/kenney-interface-select-002.ogg", 0.20), "spec": ("click/kenney-interface-select-002.ogg", 0.20),
    "timeline": ("click/kenney-interface-select-002.ogg", 0.20), "price2": ("pop/fs323738.ogg", 0.30),
    "matrix": ("click/kenney-interface-select-002.ogg", 0.20), "chips": ("click/kenney-interface-select-002.ogg", 0.18),
    "versus": ("pop/fs527522.ogg", 0.30),
}
BANNED = ("whoosh", "riser", "glitch", "maximize", "pluck", "tick-001", "impact", "ding", "swoosh", "marker")

_cache = {}


def prep(rel):
    if rel not in _cache:
        out = DST / (Path(rel).stem + ".wav")
        if not out.is_file():
            # 피크 -12dBFS 로 맞춤(짧은 소리는 LUFS 정규화하면 과하게 커진다)
            subprocess.run([FF, "-v", "error", "-y", "-i", str(LIB / rel), "-af",
                            "silenceremove=start_periods=1:start_threshold=-50dB,volume=-12dB:precision=fixed,"
                            "afade=t=out:st=0.12:d=0.05,atrim=0:0.2", "-ar", "48000", "-ac", "1", str(out)], check=True)
            # 실제 피크를 재서 -12dBFS 로 맞춘다(loudnorm 의 TP 는 -9 미만을 받지 않아 실패했다)
            r = subprocess.run([FF, "-hide_banner", "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            import re as _re
            mx = _re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr)
            gain = -12.0 - float(mx.group(1)) if mx else 0.0
            subprocess.run([FF, "-v", "error", "-y", "-i", str(out), "-af", "volume=%.2fdB" % gain,
                            "-ar", "48000", "-ac", "1", str(out.with_suffix(".n.wav"))], check=True)
            out.with_suffix(".n.wav").replace(out)
        _cache[rel] = "sfx_calm/" + out.name
    return _cache[rel]


def main():
    sp = OUT / "scenes.json"
    d = json.loads(sp.read_text(encoding="utf-8"))
    n_scene = n_ev = 0
    for s in d["scenes"]:
        m = s.get("media") or {}
        if m.get("type") != "motion":
            continue
        kind = m.get("kind", "")
        v = m.get("vars") or {}
        old = [e for e in (s.get("sfx") or []) if "natsound" not in str(e.get("src", ""))]
        ats = sorted(float(e.get("at", 0)) for e in old) or [0.1]
        key = kind
        if kind == "type3d" and str(v.get("kicker", "")).startswith("PART"):
            key = "chapter"
        rel, vol = PALETTE.get(key, PALETTE["headline"])
        src = prep(rel)
        new = []
        if kind in ("list", "rank", "spec", "timeline", "matrix", "chips"):
            n_items = len(v.get("items", []) or v.get("rows", []) or v.get("groups", [])) or 1
            base = ats[0]
            for k in range(n_items):
                at = ats[k + 1] if k + 1 < len(ats) else base + (0.4 if kind == "matrix" else 0.25) + 0.28 * k
                new.append({"at": round(at, 3), "src": src, "volume": vol, "kind": key})
        elif kind == "versus":
            new.append({"at": 0.3, "src": src, "volume": vol, "kind": key})   # VS 원이 착지하는 순간
        elif kind in ("counter", "stat3d", "bignum", "ring"):
            new.append({"at": round(max(ats), 3), "src": src, "volume": vol, "kind": key})   # 숫자 착지 1번
        else:
            first = ats[0]
            if kind == "type3d" and len(ats) > 1:
                first = ats[1]       # 단어가 솟는 순간
            new.append({"at": round(first, 3), "src": src, "volume": vol, "kind": key})
        s["sfx"] = new
        n_scene += 1
        n_ev += len(new)
    # 금지 소리 남았는지 마지막 확인
    left = [(s["id"], e["src"]) for s in d["scenes"] for e in (s.get("sfx") or [])
            if any(b in e["src"].lower() for b in BANNED)]
    sp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("모션 %d장면 · 효과음 %d개 (금지 소리 남음: %s)" % (n_scene, n_ev, left or "없음"))


if __name__ == "__main__":
    main()
