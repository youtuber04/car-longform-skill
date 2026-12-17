# -*- coding: utf-8 -*-
"""모션 노드별 설명 + 대본 끝까지 유지 (사용자 지시 2026-11-13, 사이버캡 영상).

  "모션 그래픽에 있는 노드별로 너가 설명해주면서 모션 그래픽도 그 노드에 따라 변경돼야 돼."
  "이런 모션 그래픽 나올 때 너무 빨리 없어져. 대본이 끝나야지 없어지게 맞춰."

설정 OUT/_motion_nodes.json (모션 머리 장면 번호가 키):
  {"125": {"pieces": {"125": ["한국 규제 흐름을 …", "2024년에는 …", "…"]},   # 그 장면 대본을 문장 조각으로 다시 녹음(선택)
           "span": [125],                                                 # 모션이 떠 있는 장면들(머리 + 뒤 설명 문장)
           "at": ["125:1", "125:2", "125:3", "125:4"],                    # 항목 i 를 말하기 시작하는 곳 = "장면:조각번호"
           "focus": [["118:0", 1]]}}                                      # (선택) 다시 짚는 순간 → 그 항목 다시 강조
  · 조각으로 다시 녹음하지 않은 장면은 조각 0 = 그 장면 시작.
  · span 이 2장면 이상이면 모션은 그 장면들 길이 합만큼 렌더되고, 장면마다 잘라 넣어 대본이 끝날 때까지 화면에 남는다.

사용(순서):
  python motion_nodes.py OUT tts     # 조각 녹음(Charon) → audio/NN.wav 교체(원본 audio/_pre_nodes), 대본 갱신, span 머리 무음 패딩 되돌림
  python motion_nodes.py OUT apply   # build.py render 뒤·모션 렌더 전: vars.at/focus·span_dur·긴 배경 → 바뀐 모션은 _redo_motion.txt
  python motion_nodes.py OUT cut     # 조립 직전: 긴 모션을 장면별로 잘라 media.src 교체 + 항목마다 작은 클릭 효과음
(_final_run.sh 가 apply·cut 을 자동으로 부른다. tts 는 대본을 바꿀 때 한 번.)
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
SK = Path(__file__).resolve().parent
FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
GAP = 0.30   # 조각 사이 숨 고르기


def wdur(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def rd(p):
    with wave.open(str(p)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16); sr = w.getframerate(); ch = w.getnchannels()
    if ch > 1:
        a = a.reshape(-1, ch)[:, 0]
    return a, sr


def wr(p, a, sr):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.astype(np.int16).tobytes())


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def cfg(out):
    p = out / "_motion_nodes.json"
    return {int(k): v for k, v in load(p).items()} if p.is_file() else {}


def offsets(out, sid):
    p = out / "audio" / "_nodes" / ("%d.json" % sid)
    return load(p)["starts"] if p.is_file() else [0.0]


def pos(out, ref, starts):
    sid, k = (ref.split(":") + ["0"])[:2]
    sid, k = int(sid), int(k)
    o = offsets(out, sid)
    return starts[sid] + (o[k] if k < len(o) else 0.0)


# ---------------------------------------------------------------- tts
def cmd_tts(out):
    C = cfg(out)
    sys.path.insert(0, str(SK)); sys.path.insert(0, str(SK / "engines"))
    os.environ.setdefault("KIE_TTS_CRACKLE_MAX", "0.5"); os.environ.setdefault("KIE_TTS_QC_TRIES", "8")
    import engine_kie as E
    files = [out / "scenes_tts.json", out / "scenes.json", out / "scenes_script.json"]
    docs = {f: load(f) for f in files if f.is_file()}
    by = {s["id"]: s for s in docs[files[0] if files[0] in docs else files[1]]["scenes"]}
    order = [s["id"] for s in docs[files[0] if files[0] in docs else files[1]]["scenes"]]
    (out / "audio" / "_nodes").mkdir(parents=True, exist_ok=True)
    (out / "audio" / "_pre_nodes").mkdir(parents=True, exist_ok=True)
    for H, c in C.items():
        # span 머리: 5초 무음 패딩(motion_min5)은 뒤 문장과 사이에 빈틈을 만든다 → 원래 음성으로 되돌림
        if len(c.get("span", [H])) > 1 and not c.get("pieces", {}).get(str(H)):
            hp = out / by[H]["audio"]           # 음성 파일 이름은 장면 번호 두 자리(08.wav)일 수 있다 → 대본의 audio 경로를 쓴다
            pp = out / "audio" / "_pre_pad" / hp.name
            if pp.is_file():
                shutil.copy2(pp, hp); pp.unlink()
                print("  %d 무음 패딩 되돌림(뒤 문장까지 모션 유지)" % H)
        for sid, texts in (c.get("pieces") or {}).items():
            sid = int(sid)
            meta = out / "audio" / "_nodes" / ("%d.json" % sid)
            text = " ".join(texts)
            if meta.is_file() and load(meta).get("texts") == texts:
                for f, d in docs.items():      # 지난번에 녹음만 되고 대본 저장 전에 끊긴 경우도 맞춰 둔다
                    for s in d["scenes"]:
                        if s["id"] == sid:
                            s["narration"] = text
                    save(f, d)
                continue
            ap = out / by[sid]["audio"]
            if not (out / "audio" / "_pre_nodes" / ap.name).is_file():
                src = out / "audio" / "_pre_pad" / ap.name
                shutil.copy2(src if src.is_file() else ap, out / "audio" / "_pre_nodes" / ap.name)
            i = order.index(sid)
            prev = by[order[i - 1]]["narration"] if i else ""
            nxt = by[order[i + 1]]["narration"] if i + 1 < len(order) else ""
            segs, sr = [], None
            for k, t in enumerate(texts):
                tmp = out / "audio" / "_nodes" / ("%d_%d.wav" % (sid, k))
                if not (tmp.is_file() and tmp.stat().st_size > 2000):   # 끊겼다 다시 돌리면 받은 조각은 그대로
                    for tr in range(4):
                        try:
                            E.tts(t, tmp, voice="Charon", verbose=False, prev_text=(texts[k - 1] if k else prev),
                                  next_text=(texts[k + 1] if k + 1 < len(texts) else nxt))
                            break
                        except Exception as ex:  # noqa: BLE001  (서버 시간 초과 등)
                            print("  [재시도 %d] %d_%d %s" % (tr + 1, sid, k, ex)); tmp.unlink(missing_ok=True)
                    else:
                        raise SystemExit("녹음 실패: %d_%d" % (sid, k))
                a, r = rd(tmp)
                if sr and r != sr:
                    raise SystemExit("샘플레이트가 다름: %s" % tmp)
                sr = r
                # 앞뒤 무음 정리(조각 경계를 정확히)
                nz = np.where(np.abs(a) > 300)[0]
                if len(nz):
                    a = a[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.08 * sr)]
                segs.append(a)
            starts, buf, t0 = [], [], 0.0
            for k, a in enumerate(segs):
                starts.append(round(t0, 3)); buf.append(a); t0 += len(a) / sr
                if k + 1 < len(segs):
                    buf.append(np.zeros(int(GAP * sr), np.int16)); t0 += GAP
            buf.append(np.zeros(int(0.25 * sr), np.int16))
            wr(ap, np.concatenate(buf), sr)
            (out / "audio" / "_pre_pad" / ap.name).unlink(missing_ok=True)
            save(meta, {"texts": texts, "starts": starts})
            for f, d in docs.items():
                for s in d["scenes"]:
                    if s["id"] == sid:
                        s["narration"] = text
                save(f, d)
            by[sid]["narration"] = text
            print("  %d 조각 %d개 녹음 → %.2f초  %s" % (sid, len(texts), wdur(ap), starts))
    for f, d in docs.items():
        save(f, d)
    print("노드 대본 녹음 끝 — make_scenes.py 를 다시 돌리면 이 대본이 옛 문장으로 돌아가니 make_scenes.py 에도 같은 문장을 넣을 것")


# ---------------------------------------------------------------- apply
def _bg(out, H, T):
    """span 모션 배경(mbg)이 모션보다 짧으면 끝이 멈춘다 → 프로젝트 build.make_clip 으로 T+0.9 초 다시 자름."""
    dst = out / "footage" / ("mbg_%03d.mp4" % H)
    d = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dst)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip() or 0) if dst.is_file() else 0
    if d >= T + 0.5:
        return False
    plan = load(out / "_plan.json")
    clip = dict(plan[str(H)]["clip"])
    clip["len"] = max(float(clip.get("len", 0)), (T + 1.2) * float(clip.get("speed", 1)))
    plan[str(H)]["clip"] = clip
    (out / "_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("proj_build", out / "build.py")
    B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    dst.unlink(missing_ok=True)
    B.make_clip(clip, T + 0.9, dst, H)
    print("  %d 모션 배경 %.1f→%.1f초로 다시 자름" % (H, d, T + 0.9))
    return True


def _bg_items(out, H, T, at, items):
    """항목별 배경(사용자 지시 2026-11-22 GLC 1:57): 목록 카드에서 항목 i 를 말하기 시작하는 순간 배경을 그 항목 화면으로.
    items = [[소스, 시작초], ...] (항목 수만큼). 머리(첫 항목 전) 구간은 _plan.json 의 원래 클립."""
    dst = out / "footage" / ("mbg_%03d.mp4" % H)
    sigf = out / "footage" / ("mbg_%03d.items.json" % H)
    sig = json.dumps([items, at, round(T, 2)], ensure_ascii=False)
    if dst.is_file() and sigf.is_file() and sigf.read_text(encoding="utf-8") == sig:
        # build.py render 가 mbg 를 머리 클립(짧은 것)으로 다시 만들었으면 표시만 남고 배경이 짧아 카드가 멈춘다(2026-12-06 폴스타) → 길이도 확인
        d0 = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dst)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip() or 0)
        if d0 >= T + 0.5:
            return False
    spec = importlib.util.spec_from_file_location("proj_build", out / "build.py")
    B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    plan = load(out / "_plan.json")
    head = dict(plan[str(H)]["clip"])
    bounds = [0.0] + [float(a) for a in at] + [T + 0.9]
    segs = []
    tmpd = out / "footage" / ("_mbg_%03d_parts" % H); tmpd.mkdir(exist_ok=True)
    for i in range(len(bounds) - 1):
        ln = max(0.4, bounds[i + 1] - bounds[i])
        if i == 0:
            c = dict(head)
        else:
            src, st = items[min(i - 1, len(items) - 1)]
            c = {"src": src, "start": float(st), "speed": 1.0, "thr": 0.15}
        c["len"] = ln + 0.3
        part = tmpd / ("p%02d.mp4" % i)
        part.unlink(missing_ok=True)
        B.make_clip(c, ln, part, H + i)
        segs.append(part)
    lst = tmpd / "list.txt"
    lst.write_text("".join("file '%s'" % s.as_posix() + chr(10) for s in segs), encoding="utf-8")
    dst.unlink(missing_ok=True)
    subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(dst)], check=True)
    sigf.write_text(sig, encoding="utf-8")
    print("  %d 모션 배경을 항목별 %d구간으로 새로 만듦" % (H, len(segs)))
    return True


def cmd_apply(out):
    C = cfg(out)
    sp = out / "scenes.json"; d = load(sp)
    order = [s["id"] for s in d["scenes"]]; by = {s["id"]: s for s in d["scenes"]}
    t, starts = 0.0, {}
    for s in d["scenes"]:
        starts[s["id"]] = t; t += wdur(out / s["audio"])
    redo = []
    sigdir = out / "media" / "_nodes_sig"; sigdir.mkdir(parents=True, exist_ok=True)
    for H, c in C.items():
        span = [int(x) for x in c.get("span", [H])]
        assert span == order[order.index(H):order.index(H) + len(span)], "span 은 머리부터 이어진 장면이어야 함: %s" % span
        T = sum(wdur(out / by[x]["audio"]) for x in span)
        m = by[H]["media"]; v = m.setdefault("vars", {})
        if c.get("at"):
            v["at"] = [round(pos(out, r, starts) - starts[H], 3) for r in c["at"]]
        if c.get("focus"):
            v["focus"] = [[round(pos(out, r, starts) - starts[H], 3), int(i)] for r, i in c["focus"]]
        m["span_dur"] = round(T, 3)
        if m.get("bg") and c.get("bg_items") and v.get("at"):
            bg_new = _bg_items(out, H, T, v["at"], c["bg_items"])
        else:
            bg_new = _bg(out, H, T) if m.get("bg") else False
        sig = hashlib.md5(json.dumps([v, m["span_dur"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        sf = sigdir / ("%d.txt" % H)
        mo = out / "media" / ("%02d_motion.mp4" % H)
        if bg_new or not mo.is_file() or not sf.is_file() or sf.read_text() != sig:
            mo.unlink(missing_ok=True); redo.append(str(H))
        sf.write_text(sig)
        print("  %d %s  %d장면 %.1f초  항목 시각 %s" % (H, m.get("kind"), len(span), T, v.get("at")))
    save(sp, d)
    if redo:
        rp = out / "_redo_motion.txt"
        old = [x for x in re.split(r"[,\s]+", rp.read_text(encoding="utf-8")) if x] if rp.is_file() else []
        rp.write_text(",".join(sorted(set(old + redo), key=int)), encoding="utf-8")
    print("노드 적용 %d개%s" % (len(C), (" · 다시 렌더: " + ",".join(redo)) if redo else ""))


# ---------------------------------------------------------------- cut
def cmd_cut(out):
    C = cfg(out)
    sp = out / "scenes.json"; d = load(sp)
    by = {s["id"]: s for s in d["scenes"]}
    sdir = out / "media" / "span"; sdir.mkdir(parents=True, exist_ok=True)
    click = out / "sfx_calm" / "chart_click.wav"   # 그래프 영상이 없는 작업 폴더엔 이 소리가 없다 → 만든다(목록 클릭과 같은 소리)
    if not click.is_file():
        click.parent.mkdir(exist_ok=True)
        subprocess.run([FF, "-v", "error", "-y", "-i", str(Path.home() / ".claude/skills/sound-effects/sfx/click/kenney-interface-select-002.ogg"),
                        "-ac", "1", "-ar", "24000", str(click)], check=True)
    n = 0
    for H, c in C.items():
        span = [int(x) for x in c.get("span", [H])]
        mo = out / "media" / ("%02d_motion.mp4" % H)
        if not mo.is_file():
            raise SystemExit("모션 없음: %s" % mo)
        t = 0.0
        ev = sorted((by[H]["media"].get("vars") or {}).get("at") or [])
        for x in span:
            du = wdur(out / by[x]["audio"])
            if len(span) > 1:
                o = sdir / ("%d_%d.mp4" % (H, x))
                if not o.is_file() or o.stat().st_mtime < mo.stat().st_mtime:
                    subprocess.run([FF, "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(mo), "-t", "%.3f" % (du + 0.05), "-an",
                                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(o)], check=True)
                    n += 1
                by[x]["media"]["src"] = "media/span/" + o.name
                if x != H:
                    by[x]["media"]["span_of"] = H
            # 항목이 켜질 때 작은 클릭(조용한 방 기준 — 낮고 짧게)
            sf = by[x].setdefault("sfx", [])
            sf[:] = [e for e in sf if e.get("kind") != "node"]
            for a in ev:
                if t + 0.3 <= a < t + du:
                    sf.append({"src": "sfx_calm/chart_click.wav", "at": round(a - t + 0.3, 3), "volume": 0.14, "kind": "node"})
            t += du
    save(sp, d)
    print("노드 모션 장면별 자르기 %d개 새로" % n)



def cmd_check(out):
    """항목이 여러 개인 모션(list·spec·matrix·timeline·rank)인데 _motion_nodes.json 에 항목 읽기(at)가 없으면 실패.
    사용자 지시 2026-11-17: "모션 그래픽 나올 때 가만히 있으면 안 돼. 나레이션이 1번 뭐뭐, 2번 뭐뭐 … 읽어줘야 된다."
    → 카드의 항목 수만큼 내레이션이 항목을 차례로 말하고(at), 그동안 카드가 떠 있어야(span) 통과."""
    sc = json.loads((out / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    c = cfg(out)
    bad = []
    for s in sc:
        m = s.get("media", {})
        if m.get("type") != "motion" or m.get("kind") not in ("list", "spec", "matrix", "timeline", "rank"):
            continue
        v = m.get("vars", {})
        n = len(v.get("items") or v.get("rows") or v.get("events") or v.get("nodes") or [])
        e = c.get(int(s["id"]))
        if n >= 2 and (not e or len(e.get("at", [])) < n):
            bad.append((s["id"], m.get("kind"), n, s.get("narration", "")[:30]))
    if bad:
        print("[중단] 항목을 읽지 않는 목록 모션 %d개 — _motion_nodes.json 에 span·at(항목마다 읽는 문장) 또는 pieces(항목 열거 녹음)를 넣을 것:" % len(bad))
        for b in bad:
            print("  장면 %s %s 항목 %d개 | %s" % b)
        sys.exit(1)
    print("목록 모션 항목 읽기 OK")

if __name__ == "__main__":
    o = Path(sys.argv[1]).resolve()
    {"tts": cmd_tts, "apply": cmd_apply, "cut": cmd_cut, "check": cmd_check}[sys.argv[2]](o)
