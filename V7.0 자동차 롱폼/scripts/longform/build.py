# -*- coding: utf-8 -*-
"""TTS 뒤: 장면 배정 → 실사 클립·모션 배경·그래프 렌더 → scenes.json 갱신 (TTS 원본은 scenes_tts.json)
규칙: 문장 속 차 = 그 차 공식 영상 / 한 영상 최대 3장면·12장면 안 재등장 금지 / 영상 앞 6%·뒤 12%(로고·자막 끝카드) 제외 /
      움직임 큰 구간 우선 / 원본 검은 테두리 자동 제거 / 정지 방지 느린 드리프트
python build.py assign   → _plan.json
python build.py render   → footage/sNNN.mp4 · footage/mbg_NNN.mp4 · charts/<이름>_NNN.mp4 + scenes.json
"""
import json
import math
import shutil
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import movewin  # noqa: E402
import charts as CH  # noqa: E402

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
INFO = json.loads((OUT / "_search/src_info.json").read_text(encoding="utf-8"))
BAN = json.loads((OUT / "_search/ban.json").read_text(encoding="utf-8"))
CHART_BG = {"trim": "gv90", "range": "gv90", "rivals": "maybach", "magma": "magma"}
GAP, MAXUSE = 12, 10
# GV90 화면 묶음: 장면 주제 풀이 모자라면 같은 묶음 안에서 빌려 쓴다(같은 차)
GROUP = {"gv90": ["gv90_int", "neolun", "neolun_int"], "neolun": ["neolun_int", "gv90"], "neolun_int": ["neolun", "gv90_int", "gv90"], "gv90_int": ["gv90", "neolun_int"]}
# 문장이 그 차를 직접 말하지 않는 장면은 같은 브랜드·시장 화면으로 분산(소스 반복 방지)
SUBJ_FIX = {int(k): v for k, v in {"258": "genesis_other", "259": "lexus_lm", "260": "maybach", "263": "byd", "100": "byd", "133": "byd", "203": "tesla_fsd", "261": "maybach", "267": "genesis_other", "269": "genesis_other", "271": "magma", "10": "robotaxi", "15": "china_ev", "19": "genesis_other", "44": "genesis_other", "51": "genesis_other", "135": "robotaxi", "139": "robotaxi", "172": "crash", "174": "crash", "175": "crash", "205": "escalade", "243": "genesis_other", "252": "lexus_lm", "255": "robotaxi", "257": "genesis_other", "262": "escalade", "268": "magma", "270": "genesis_other"}.items()}
# 문장 → 정확한 원본 구간 고정(시각 격자로 눈 확인, 2026-11-29)  {id: [소스 stem, 시작초]}
PIN = {}


def dur_of(p):
    if p in INFO:
        return INFO[p]["dur"]
    d = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(OUT / "source" / (p + ".mp4"))],
                             capture_output=True, text=True).stdout or 0)
    INFO[p] = {"dur": d, "motion": [float(x) for x in movewin.motion_profile(OUT / "source" / (p + ".mp4"))]}
    return d


def pools():
    P = {}
    for f in sorted((OUT / "source").glob("*.mp4")):
        stem = f.stem
        if stem in BAN["ban"]:
            continue
        k = BAN["move"].get(stem, stem.split("__")[0])
        P.setdefault(k, []).append(stem)
    return P


def wav_dur(p):
    w = wave.open(str(OUT / p)); d = w.getnframes() / float(w.getframerate()); w.close(); return d


CLIP = json.loads((OUT / "_search/clip.json").read_text(encoding="utf-8")) if (OUT / "_search/clip.json").is_file() else {}


def pick_window(stem, need, used_w, thr=0.15, motion_first=False):
    """CLIP 차 점수(0.5초마다, +면 차가 또렷 / -면 얼굴·글자·로고·검은 화면) 우선 + 움직임.
    차가 안 보이는 순간이 15% 넘는 구간은 쓰지 않는다(2026-11-10 검증 시트: 얼굴·춤·글자 화면 지적)"""
    d = dur_of(stem); prof = np.array(INFO[stem]["motion"] or [0]); car = np.array(CLIP.get(stem) or [])
    r = BAN.get("range", {}).get(stem)
    lo, hi = (d * r[0], d * r[1]) if r else (d * 0.06, d * 0.88)
    best, bs = None, -1e9
    n = int(math.ceil(need))
    for s in np.arange(lo, max(lo + 0.01, hi - need), 0.5):
        e = s + need
        if e > hi or any(not (e <= a or s >= b) for a, b in list(used_w) + [tuple(x) for x in BAN.get("badwin", {}).get(stem, [])]):
            continue
        i0 = int(s); w = prof[i0:i0 + n]
        mot = float(np.percentile(w, 25)) if len(w) else 0
        if len(car):
            c = car[int(s * 2):int(e * 2)]
            if len(c) == 0:
                continue
            if (c < 0).mean() > thr:
                continue
            if motion_first and len(w) and w.min() < 3.0:
                continue
            sc = (float(np.percentile(w, 10)) if len(w) else 0) + float(c.mean()) if motion_first else float(c.mean()) * 10 + min(mot, 10) * 0.3
        else:
            sc = mot
        if sc > bs:
            best, bs = float(s), sc
    return best, bs


def assign():
    d = json.loads((OUT / "scenes_tts.json").read_text(encoding="utf-8"))
    P = pools(); uses, last, windows = {}, {}, {}
    plan = {}

    def take(subj, need, idx, bg_only_ok=False, mf=False):
        cands = [s for s in P.get(subj, []) if bg_only_ok or s not in BAN["bg_only"]]
        extra = [s for g in GROUP.get(subj, []) for s in P.get(g, []) if s not in BAN["bg_only"]]
        if bg_only_ok:
            cands += [s for s in BAN["bg_only"] if s.startswith(subj + "__")]
        for thr, gap in ((0.15, GAP), (0.15, 6), (0.15, 2), (0.35, 6), (0.35, 2), (0.6, 2), (1.01, 2), (1.01, 1)):
            mx = MAXUSE
            ok = [s for s in cands if uses.get(s, 0) < mx and idx - last.get(s, -99) > gap]
            if not ok:   # 같은 차 묶음에서 빌림
                ok = [s for s in extra if uses.get(s, 0) < mx and idx - last.get(s, -99) > gap]
            ok.sort(key=lambda s: (uses.get(s, 0), -float(np.mean(CLIP.get(s) or [0]))))
            for s in ok:
                need2 = need
                st, sc = pick_window(s, need2, windows.get(s, []), thr, mf)
                if st is None:   # 짧은 영상: 0.7배 느리게
                    need2 = need * 0.7; st, sc = pick_window(s, need2, windows.get(s, []), thr, mf)
                if st is None:
                    continue
                uses[s] = uses.get(s, 0) + 1; last[s] = idx; windows.setdefault(s, []).append((st, st + need2))
                return {"src": s, "start": round(st, 2), "len": round(need2, 2), "speed": round(need2 / need, 3), "thr": thr}
        return None

    scenes = d["scenes"]; i = 0
    for k, (src, st) in PIN.items():   # 고정 구간은 다른 장면이 못 쓰게 먼저 예약
        uses[src] = uses.get(src, 0) + 1
        windows.setdefault(src, []).append((st, st + wav_dur("audio/%02d.wav" % k) + 0.9))
    while i < len(scenes):
        s = scenes[i]; m = s["media"]
        if s.get("natsound"):   # 현장음 장면은 test_sound_breaks 가 만든 원본 클립 그대로(2026-11-29)
            i += 1; continue
        need = wav_dur(s["audio"]) + 0.9   # 잡음 재생성으로 길이가 조금 바뀌어도 모자라지 않게
        if m.get("chart"):
            j = i
            while j < len(scenes) and scenes[j]["media"].get("chart") == m["chart"]:
                j += 1
            tot = sum(wav_dur(x["audio"]) for x in scenes[i:j]) + 0.4
            # 그래프 배경 = 계속 움직이는 4초 조각 몽타주(정지 판정 방지). 같은 브랜드 소스 먼저, 모자라면 전체에서
            segs, got = [], 0.0
            pool = P.get(CHART_BG[m["chart"]], []) + [x for v in P.values() if len(v) >= 4 for x in v]   # 소스 적은 차종은 몽타주에 안 씀
            for s2 in pool:
                if got >= tot:
                    break
                if s2 in [x[0] for x in segs]:
                    continue
                prof = np.array(INFO.get(s2, {}).get("motion") or [0]); car = np.array(CLIP.get(s2) or [])
                d2 = dur_of(s2)
                for st in range(int(d2 * 0.08), int(d2 * 0.85) - 3):
                    w = prof[st:st + 3]
                    if len(w) < 3 or w.min() < 7.0:
                        continue
                    if any(not (st + 3 <= a or st >= b2) for a, b2 in list(windows.get(s2, [])) + [tuple(x) for x in BAN.get("badwin", {}).get(s2, [])]):
                        continue
                    if len(car) and (car[st * 2:(st + 3) * 2] < 0).mean() > 0.35:
                        continue
                    segs.append((s2, float(st), 3.0)); windows.setdefault(s2, []).append((st, st + 3)); got += 3.0
                    break
            t = {"montage": [[str(OUT / "source" / (x[0] + ".mp4")), x[1], x[2]] for x in segs]}
            plan[str(s["id"])] = {"chart": m["chart"], "ids": [x["id"] for x in scenes[i:j]], "bg": t}
            i = j; continue
        subj = SUBJ_FIX.get(s["id"], m["subj"]); m["subj"] = subj
        if s["id"] in PIN:
            src, st = PIN[s["id"]]
            plan[str(s["id"])] = {"kind": m["type"], "subj": subj, "clip": {"src": src, "start": st, "len": round(need, 2), "speed": 1.0, "thr": "pin"}}
            last[src] = i; i += 1; continue
        t = take(subj, need, i, mf=(m["type"] == "motion"))   # 모션 배경은 매초 움직이는 구간 우선(숫자 카드 정지 방지)
        plan[str(s["id"])] = {"kind": m["type"], "subj": subj, "clip": t}
        if t is None:
            print("[부족]", s["id"], m["subj"])
        i += 1
    (OUT / "_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    c = Counter(v["clip"]["src"] for v in plan.values() if v.get("clip"))
    print("배정 %d · 소스 %d편 사용 · 최다 %s" % (len(plan), len(c), c.most_common(3)))


def detect_border(stem, a, b):
    src = OUT / "source" / (stem + ".mp4"); n = max(3, int((b - a) * 2))
    r = subprocess.run([FF, "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", str(src), "-vf",
                        "fps=%g,scale=320:180,format=gray" % (n / max(b - a, 0.5)), "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(r, np.uint8)[: (len(r) // 57600) * 57600].reshape(-1, 180, 320).astype(float)
    bs = []
    for f in fr:
        rows, cols = np.where(f.mean(1) > 22)[0], np.where(f.mean(0) > 22)[0]
        if len(rows) >= 20 and len(cols) >= 40:
            bs.append((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))
    if not bs:
        return None
    bs = np.array(bs); x0, y0 = bs[:, 0].max(), bs[:, 1].max(); x1, y1 = bs[:, 2].min(), bs[:, 3].min()
    if x1 - x0 < 160 or y1 - y0 < 90:
        x0, y0, x1, y1 = np.median(bs, 0)
    x0, y0, x1, y1 = x0 + 2 * (x0 > 0), y0 + 2 * (y0 > 0), x1 - 2 * (x1 < 320), y1 - 2 * (y1 < 180)
    w, h = x1 - x0, y1 - y0
    if w / h > 16 / 9:
        nw = h * 16 / 9; x0 += (w - nw) / 2; w = nw
    else:
        nh = w * 9 / 16; y0 += (h - nh) / 2; h = nh
    if w >= 316:
        return None
    return [float(x0) / 320, float(y0) / 180, float(w) / 320, float(h) / 180]


def make_clip(t, dur, dst, k):
    """실사 클립: 테두리 제거 + 1.08배 확대 후 등속 드리프트(정지 방지·가장자리 글자 밀어냄) + 길이 맞춤"""
    if dst.is_file():
        return
    s, ln, sp = t["start"], t["len"], t["speed"]
    bc = BAN.get("crop", {}).get(t["src"]) or detect_border(t["src"], s, s + ln)   # 소스별 고정 확대(영어 설명 글자 밀어내기) 우선
    crop = "crop=iw*%g:ih*%g:iw*%g:ih*%g," % (bc[2], bc[3], bc[0], bc[1]) if bc else ""
    T = max(dur, 0.5); z = 1.08
    fx = ["(iw-ow)*t/%g" % T, "(iw-ow)*(1-t/%g)" % T, "(iw-ow)*0.5", "(iw-ow)*t/%g" % T][k % 4]
    fy = ["(ih-oh)*0.5", "(ih-oh)*0.5", "(ih-oh)*t/%g" % T, "(ih-oh)*(1-t/%g)" % T][k % 4]
    vf = (crop + "setpts=PTS/%g,fps=30,scale=%d:%d,crop=1920:1080:x='%s':y='%s',setsar=1,format=yuv420p"
          % (sp, int(1920 * z) // 2 * 2, int(1080 * z) // 2 * 2, fx, fy))
    subprocess.run([FF, "-v", "error", "-y", "-ss", str(s), "-t", str(ln + 0.2), "-i", str(OUT / "source" / (t["src"] + ".mp4")),
                    "-vf", vf, "-t", str(dur), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(dst)], check=True)


def render():
    d = json.loads((OUT / "scenes_tts.json").read_text(encoding="utf-8"))
    plan = json.loads((OUT / "_plan.json").read_text(encoding="utf-8"))
    (OUT / "footage").mkdir(exist_ok=True); (OUT / "charts").mkdir(exist_ok=True)
    byid = {s["id"]: s for s in d["scenes"]}
    jobs, chart_jobs = [], []
    for sid, p in plan.items():
        sid = int(sid); s = byid[sid]
        if p.get("chart"):
            chart_jobs.append(p); continue
        if not p["clip"]:
            continue
        dur = wav_dur(s["audio"]) + 0.9
        if p["kind"] == "motion":
            dst = OUT / "footage" / ("mbg_%03d.mp4" % sid)
            s["media"].update({"bg": "footage/" + dst.name, "bg_start": 0, "src": "media/%02d_motion.mp4" % sid})
        else:
            dst = OUT / "footage" / ("s%03d.mp4" % sid)
            s["media"]["src"] = "footage/" + dst.name
        s["media"]["from"] = p["clip"]
        jobs.append((p["clip"], dur, dst, sid))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda a: make_clip(*a), jobs))
    print("실사 클립 %d개" % len(jobs))
    if "--no-charts" in sys.argv:
        (OUT / "scenes.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8"); return
    charts = json.loads((OUT / "scenes_script.json").read_text(encoding="utf-8"))["charts"]

    def do_chart(p):
        ids = p["ids"]; durs = [wav_dur(byid[i]["audio"]) for i in ids]; tot = sum(durs) + 0.4
        full = OUT / "charts" / ("%s_full.mp4" % p["chart"])
        if not full.is_file():
            bg = p["bg"]
            if bg.get("montage"):
                CH.render(charts[p["chart"]], tot, [tuple(x) for x in bg["montage"]], 0, str(full))
            else:
                CH.render(charts[p["chart"]], tot, str(OUT / "source" / (bg["src"] + ".mp4")), bg["start"], str(full))
        t = 0.0
        for i, du in zip(ids, durs):
            dst = OUT / "charts" / ("%s_%03d.mp4" % (p["chart"], i))
            if not dst.is_file():
                subprocess.run([FF, "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(full), "-t", "%.3f" % (du + 0.05), "-an",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(dst)], check=True)
            byid[i]["media"]["src"] = "charts/" + dst.name; byid[i]["media"]["type"] = "footage"
            t += du
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(do_chart, chart_jobs))
    print("그래프 %d묶음" % len(chart_jobs))
    (OUT / "scenes.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    {"assign": assign, "render": render}[sys.argv[1]]()
