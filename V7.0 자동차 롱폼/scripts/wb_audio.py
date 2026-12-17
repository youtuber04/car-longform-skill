# -*- coding: utf-8 -*-
"""audio_fx.py 래퍼 — wb_motion 의 새 종류(type3d/stat3d/duo3d/wbars)에도 애니메이션 시각에 맞춘 효과음을 넣는다.
스킬 공유 파일은 고치지 않고 place() 만 바꿔 끼운다. 배경음악은 scenes.json no_bgm 으로 끈다.
실행: python wb_audio.py <OUT>
"""
import sys
from pathlib import Path

SK = Path(__file__).resolve().parent   # 이 스킬의 scripts (원본 국뽕 스킬과 분리)
sys.path.insert(0, str(SK))
import audio_fx as af  # noqa: E402

ORIG = af.place


def place(scene, D, prev_section, last_amb, idx):
    m = scene.get("media") or {}
    v = m.get("vars") or {}
    kind = m.get("kind") if m.get("type") == "motion" else None
    out = []
    add = lambda n, at, vol=None: out.append({"name": n, "src": "sfx/%s.mp3" % n,
                                              "at": round(max(0.0, at), 2), "volume": vol or af.LIB[n][2]})
    if kind == "type3d":
        words = str(v.get("text", "")).split()
        n = max(1, len(words))
        t0 = 0.26 if v.get("kicker") else 0.12
        land = t0 + 0.055 * n + 0.3      # wb_motion type3d v2 의 밑줄 시각
        if str(v.get("kicker", "")).startswith("PART"):
            add("riser", 0.0)          # 챕터 전환
        else:
            add("whoosh", 0.05)
        add("marker", land)            # 밑줄 스윕
        return out, last_amb
    if kind == "stat3d":
        COUNT = round(min(1.2, max(0.6, D * 0.3)), 2)
        add("whoosh", 0.06)
        add("tick", 0.12)
        add("pop", 0.12 + COUNT)       # 숫자 착지
        return out, last_amb
    if kind == "duo3d":
        add("whoosh", 0.12)
        add("whoosh", 0.30, 0.18)
        add("pop", 0.62)               # VS
        return out, last_amb
    if kind == "img3d":
        add("whoosh", 0.05)
        for i in range(len((v.get("pins") or [])[:4])):
            add("pop", 0.9 + 0.32 * i, 0.22)
        return out, last_amb
    if kind == "wbars":
        n = len(v.get("items") or [])
        gap = min(0.22, max(0.12, (D * 0.4) / max(1, n)))
        add("whoosh", 0.0)
        for i in range(n):
            add("pop", 0.25 + gap * i, 0.22)
        return out, last_amb
    return ORIG(scene, D, prev_section, last_amb, idx)


af.place = place

CC0 = Path(__file__).resolve().parent.parent / "assets" / "sfx_cc0"   # sound-effects 스킬 CC0 키트(귀로 고른 것)


def swap_cc0(out_dir: Path):
    """audio_fx 가 OUT/sfx 에 넣은 Mixkit 소리 중 whoosh·pop·riser 를 CC0 키트로 바꾼다(tick 은 길이 때문에 유지)."""
    import shutil
    for n in ("whoosh", "pop", "riser"):
        s = CC0 / ("%s.mp3" % n)
        if s.is_file() and (out_dir / "sfx").is_dir():
            shutil.copy2(s, out_dir / "sfx" / s.name)
    print("CC0 효과음 교체: whoosh, pop, riser")


if __name__ == "__main__":
    af._main()
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        swap_cc0(Path(sys.argv[1]))
