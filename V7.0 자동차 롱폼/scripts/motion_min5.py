# -*- coding: utf-8 -*-
"""[폐지 2026-11-18 — 사용자: TTS 끝나면 바로 다음 장면. trim_tail.py 를 쓴다] 모션그래픽 최소 5초 보장 (사용자 지시 2026-11-13 — "모션 그래픽을 만들면 최소 5초는 보여줘야 돼").
단 챕터 카드(type3d)는 제외 — 문장이 끝나면 바로 다음 컷(사용자 지시 2026-11-18).

장면 길이 = 그 문장 음성(audio/NN.wav) 길이라서, 문장이 짧으면 모션이 2~3초 만에 지나가 버린다
(사이버캡 영상: 18개 중 17개가 5초 미만, 챕터 카드 1.8초·스펙 카드 2.3초 → "너무 빨리 끝나").
해결: 모션 장면(media.type == "motion")의 음성 뒤에 무음을 붙여 MIN 초(기본 5.0)로 늘린다.
  - 원본 음성은 audio/_pre_pad/NN.wav 에 한 번만 보관(다시 돌려도 원본 기준으로 다시 늘림)
  - 그 장면의 모션(media/NN_motion.mp4)과 모션 배경(footage/mbg_NNN.mp4)을 지워 새 길이로 다시 만들게 하고
    _redo_motion.txt 에 장면 번호를 보탠다 → build.py render(배경 다시 자름) → render_motion_iso --only
  - 차트(그래프)는 여러 문장을 이어 쓰므로 묶음 합계로 따로 확인한다(합계 5초 미만이면 경고만)

사용: python motion_min5.py "OUT" [--min 5.0] [--check]   (TTS·잡음 정리 끝난 뒤, build.py render 전에)
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")


def wav_dur(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--min", type=float, default=5.0)
    ap.add_argument("--check", action="store_true", help="고치지 않고 짧은 장면만 보여 준다")
    a = ap.parse_args()
    out = Path(a.out)
    data = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    pre = out / "audio" / "_pre_pad"
    redo, short = [], []
    # 뒤 문장까지 모션이 이어지는 머리 장면(motion_nodes.py span)은 합계로 판단 — 머리에 무음을 넣으면 문장 사이가 끊긴다
    np_ = out / "_motion_nodes.json"
    spans = {int(k): [int(x) for x in v.get("span", [k])] for k, v in json.loads(np_.read_text(encoding="utf-8")).items()} if np_.is_file() else {}
    for sc in data["scenes"]:
        m = sc.get("media") or {}
        if m.get("type") != "motion" or not sc.get("audio"):
            continue
        sid = int(sc["id"])
        # 챕터 카드(type3d)는 늘리지 않는다 (사용자 지시 2026-11-18 — "먼저 대구 사고입니다" 뒤 3~4초 쉬지 말고 바로 다음 컷)
        # 예전에 늘려 둔 게 있으면 원래 음성으로 되돌리고 다시 렌더 대상에 넣는다
        if m.get("kind") == "type3d":
            wp = out / sc["audio"]
            if (pre / wp.name).is_file() and abs(wav_dur(pre / wp.name) - wav_dur(wp)) > 0.05:
                shutil.copy2(pre / wp.name, wp)
                for f in (out / "media" / ("%02d_motion.mp4" % sid), out / "footage" / ("mbg_%03d.mp4" % sid)):
                    if f.exists():
                        f.unlink()
                redo.append(str(sid))
                print("  %3d 챕터 카드 → 원래 길이 %.2f초로 되돌림" % (sid, wav_dur(wp)))
            continue
        if len(spans.get(sid, [])) > 1:
            byid = {int(x["id"]): x for x in data["scenes"]}
            tot = sum(wav_dur(out / byid[x]["audio"]) for x in spans[sid])
            if tot < a.min:
                print("  [경고] %d 모션 span 합계 %.1f초 < %.0f초" % (sid, tot, a.min))
            continue
        wp = out / sc["audio"]
        src = pre / wp.name if (pre / wp.name).is_file() else wp
        d0, d = wav_dur(src), wav_dur(wp)
        if d >= a.min - 0.02:
            continue
        short.append((sid, m.get("kind"), round(d, 2)))
        if a.check:
            continue
        pre.mkdir(parents=True, exist_ok=True)
        if not (pre / wp.name).is_file():
            shutil.copy2(wp, pre / wp.name)
        with wave.open(str(pre / wp.name)) as w:
            sr, ch = w.getframerate(), w.getnchannels()
        tmp = wp.with_suffix(".pad.wav")
        subprocess.run([FF, "-v", "error", "-y", "-i", str(pre / wp.name), "-af", "apad=whole_dur=%.3f" % a.min,
                        "-ar", str(sr), "-ac", str(ch), "-c:a", "pcm_s16le", str(tmp)], check=True)
        tmp.replace(wp)
        for f in (out / "media" / ("%02d_motion.mp4" % sid), out / "footage" / ("mbg_%03d.mp4" % sid)):
            if f.exists():
                f.unlink()
        redo.append(str(sid))
        print("  %3d %-8s %.2f초 → %.1f초 (원래 %.2f초)" % (sid, m.get("kind"), d, a.min, d0))
    if a.check:
        for sid, k, d in short:
            print("  짧음 %3d %-8s %.2f초" % (sid, k, d))
    # 차트 묶음 합계
    groups = {}
    for sc in data["scenes"]:
        m = sc.get("media") or {}
        src = str(m.get("src") or "")
        g = re.match(r"charts/(.+?)_\d+\.mp4$", src)
        if g and sc.get("audio"):
            groups[g.group(1)] = groups.get(g.group(1), 0.0) + wav_dur(out / sc["audio"])
    for g, t in groups.items():
        if t < a.min:
            print("  [경고] 차트 %s 묶음 %.1f초 < %.0f초 — 문장을 더 붙이세요" % (g, t, a.min))
    # 배경 소스 구간(_plan.json clip.len)이 새 길이보다 짧으면 배경 끝이 멈춘다 → 길이+1초로 늘린다
    pp = out / "_plan.json"
    if redo and pp.is_file():
        plan = json.loads(pp.read_text(encoding="utf-8"))
        for sid in redo:
            c = (plan.get(sid) or {}).get("clip")
            if c and c.get("len", 0) * c.get("speed", 1) < a.min + 1.0:
                c["len"] = round((a.min + 1.0) * c.get("speed", 1), 2)
        pp.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    if redo:
        rp = out / "_redo_motion.txt"
        old = [x for x in re.split(r"[,\s]+", rp.read_text(encoding="utf-8")) if x] if rp.exists() else []
        rp.write_text(",".join(sorted(set(old + redo), key=int)), encoding="utf-8")
    print("모션 5초 미만 %d개%s" % (len(short), (" → 늘림·다시 렌더 대상: " + ",".join(redo)) if redo else ""))


if __name__ == "__main__":
    main()
