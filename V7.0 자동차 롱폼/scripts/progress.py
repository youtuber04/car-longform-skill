#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""작업 진행도(%) — OUT 폴더에 실제로 만들어진 파일을 세어 계산한다(감으로 말하지 않기 위해).

단계 가중치(실제 소요 시간 기준, 합 100):
  0 시작 확인 5 · 1 소스 영상 수급 5 · 2 분석·대본 15 · 3 TTS 20 · 4 소스 컷 정리 15 ·
  5 모션그래픽 15 · 6 조립·점검 5 · 7 최종 렌더 15 · 8 전달 5

백그라운드 작업 중엔 그 로그를 넘기면 진행 중인 단계를 더 정확히 계산한다:
  --render-log  Remotion 렌더 출력(“Rendered N/M”, “Encoded N/M”)
  --motion-log  motion_scenes.py 출력(“ok   NN …” 줄 수)

CLI:
  python progress.py <OUT_dir>
  python progress.py <OUT_dir> --render-log <렌더 출력 파일>
  python progress.py <OUT_dir> --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILL_DIR = Path(__file__).resolve().parent.parent
PROPS = SKILL_DIR / "remotion" / "src" / "props.json"

STAGES = [  # (key, 이름, 가중치)
    ("start", "0 시작 확인", 5),
    ("source", "1 소스 영상 수급", 5),
    ("script", "2 분석·대본", 15),
    ("tts", "3 TTS", 20),
    ("footage", "4 소스 컷 정리", 15),
    ("motion", "5 모션그래픽", 15),
    ("props", "6 조립·점검", 5),
    ("render", "7 최종 렌더", 15),
    ("deliver", "8 전달", 5),
]


def _ok(p: Path) -> bool:
    return p.is_file() and p.stat().st_size > 0


def _last_fraction(log: Path | None, patterns) -> float | None:
    if not log or not log.is_file():
        return None
    txt = log.read_text(encoding="utf-8", errors="replace")
    best = None
    for pat in patterns:
        for m in re.finditer(pat, txt):
            n, t = int(m.group(1)), int(m.group(2))
            if t > 0:
                best = n / t  # 마지막 매치가 최신
    return best


def final_video(out: Path) -> Path | None:
    """최종 mp4: OUT 바로 아래의 mp4(작업 중간 파일 폴더 audio/media/footage/motion 제외)."""
    c = [p for p in out.glob("*.mp4") if _ok(p)]
    return max(c, key=lambda p: p.stat().st_size) if c else None


def compute(out: Path, render_log: Path | None = None, motion_log: Path | None = None) -> dict:
    st = {k: 0.0 for k, _, _ in STAGES}
    detail = {k: "" for k, _, _ in STAGES}
    sp = out / "scenes.json"

    if out.is_dir():
        st["start"] = 1.0
        detail["start"] = "작업 폴더 생성"

    # 소스 영상 수급(유튜브/틱톡/IG/FB 다운로드). downloaded.json 의 개수로 판단(목표 최소 5개).
    dj = out / "source" / "downloaded.json"
    if _ok(dj):
        try:
            n = int(json.loads(dj.read_text(encoding="utf-8")).get("count", 0))
        except ValueError:
            n = 0
        st["source"] = min(1.0, n / 5.0)
        detail["source"] = "%d개 다운로드" % n

    if not _ok(sp):
        detail["script"] = "대본 작성 전"
        return _pack(st, detail)

    data = json.loads(sp.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    st["script"] = 1.0
    detail["script"] = "%d장면 / %d자" % (len(scenes), sum(len(s.get("narration", "")) for s in scenes))

    # TTS
    nar = [s for s in scenes if (s.get("narration") or "").strip()]
    done = sum(1 for s in nar if _ok(out / "audio" / ("%02d.wav" % int(s["id"]))))
    st["tts"] = done / len(nar) if nar else 1.0
    detail["tts"] = "%d/%d" % (done, len(nar))

    # 소스 컷: footage 씬의 clip + motion 배경(bg) 클립
    clips = set()
    for s in scenes:
        m = s.get("media") or {}
        if m.get("type") == "footage" and m.get("clip"):
            clips.add(m["clip"])
        if m.get("bg"):
            clips.add(Path(m["bg"]).stem)
    fdone = sum(1 for c in clips if _ok(out / "footage" / ("%s.mp4" % c)))
    st["footage"] = fdone / len(clips) if clips else 1.0
    detail["footage"] = "클립 %d/%d" % (fdone, len(clips))

    # 모션그래픽
    mot = [s for s in scenes if (s.get("media") or {}).get("type") == "motion"]
    mdone = sum(1 for s in mot if _ok(out / "media" / ("%02d_motion.mp4" % int(s["id"]))))
    if mot and motion_log:
        lf = motion_log.read_text(encoding="utf-8", errors="replace") if motion_log.is_file() else ""
        mdone = max(mdone, len(re.findall(r"(?m)^ok\s+\d+", lf)))
    st["motion"] = min(1.0, mdone / len(mot)) if mot else 1.0
    detail["motion"] = "%d/%d" % (min(mdone, len(mot)), len(mot)) if mot else "모션 0% 설정"

    # 조립: props.json 이 이 영상(같은 씬 수·제목)으로 만들어졌는가
    if PROPS.is_file():
        try:
            pj = json.loads(PROPS.read_text(encoding="utf-8"))
            if len(pj.get("scenes", [])) == len(scenes) and pj.get("title", "") == data.get("title", ""):
                st["props"] = 1.0
                detail["props"] = "%.0f초" % (pj.get("durationInFrames", 0) / max(1, pj.get("fps", 30)))
        except ValueError:
            pass

    # 최종 렌더
    fv = final_video(out)
    if fv:
        st["render"] = 1.0
        detail["render"] = fv.name
    else:
        f = _last_fraction(render_log, [r"Rendered\s+(\d+)/(\d+)", r"Encoded\s+(\d+)/(\d+)"])
        if f is not None:
            st["render"] = min(0.99, f)
            detail["render"] = "%.0f%% 프레임" % (f * 100)

    # 렌더가 시작됐거나 끝났으면 조립은 이미 끝난 것(props.json 은 다음 영상 작업 때 덮어써질 수 있다)
    if st["render"] > 0 and st["props"] < 1.0:
        st["props"] = 1.0
        detail["props"] = "렌더에 사용됨"

    # 전달
    if fv and _ok(out / "설명.txt"):
        st["deliver"] = 1.0
        detail["deliver"] = "mp4 + 설명.txt"
    return _pack(st, detail)


def _pack(st, detail) -> dict:
    total = sum(st[k] * w for k, _, w in STAGES)
    current = next((name for k, name, _ in STAGES if st[k] < 1.0), "완료")
    return {"percent": round(total), "current": current,
            "stages": [{"key": k, "name": n, "weight": w, "done": round(st[k], 3), "detail": detail[k]}
                       for k, n, w in STAGES]}


def render_text(r: dict) -> str:
    p = r["percent"]
    bar = "■" * (p // 10) + "□" * (10 - p // 10)
    cur = next((s for s in r["stages"] if s["done"] < 1.0), None)
    now = "%s (%s)" % (cur["name"], cur["detail"]) if cur and cur["detail"] else (cur["name"] if cur else "완료")
    lines = ["진행도: %s %d%%   지금: %s" % (bar, p, now)]
    for s in r["stages"]:
        mark = "✔" if s["done"] >= 1.0 else ("▶" if s is cur else "·")
        lines.append("  %s %-16s %3d%%  %s" % (mark, s["name"], round(s["done"] * 100), s["detail"]))
    return "\n".join(lines)


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--render-log", default=None)
    ap.add_argument("--motion-log", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = compute(Path(a.out_dir), Path(a.render_log) if a.render_log else None,
                Path(a.motion_log) if a.motion_log else None)
    print(json.dumps(r, ensure_ascii=False, indent=1) if a.json else render_text(r))


if __name__ == "__main__":
    _main()
