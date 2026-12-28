# -*- coding: utf-8 -*-
"""주제 매핑 + 동적 풀(소스 prefix) 배정. 20261129 소스(avante·fsd·tesla·tucson·hyundai·kia_ev9) + source_extra.
긴 실사는 pick_window 로 좋은 구간, 짧은 topic 클립은 윈도 순환. 실행: python _assign_clean.py
"""
import json, sys, wave, glob, os
sys.path.insert(0, ".")
import build
from pathlib import Path
from collections import Counter


def wd(sid):
    w = wave.open("audio/%02d.wav" % sid); x = w.getnframes() / w.getframerate(); w.close(); return x


ban = set(json.load(open("_search/ban.json", encoding="utf-8"))["ban"])
# 사용 가능한 클립을 prefix별로 수집
POOLS = {}
for f in sorted(glob.glob("source/*.mp4")) + sorted(glob.glob("source_extra/*.mp4")):
    s = os.path.basename(f)[:-4]
    if s in ban:
        continue
    POOLS.setdefault(s.split("__")[0], []).append(s)
# 장면 주제 → 소스 prefix 우선순위
MAP = {
    "korea_tesla": ["tesla", "fsd"], "fsd": ["fsd", "tesla"], "evdrive": ["tesla", "fsd", "evdrive"], "tesla_china": ["tesla", "fsd"],
    "hyundai": ["avante", "tucson", "hyundai", "kia_ev9"],
    "charging": ["charging", "tesla"], "money": ["money", "avante", "tesla"],
    "factory": ["factory", "tucson"], "seoul": ["avante", "tesla", "money"],
}


def clips_for(subj):
    out = []
    for pre in MAP.get(subj, ["tesla", "fsd"]):
        out += POOLS.get(pre, [])
    return out or (POOLS.get("tesla", []) + POOLS.get("fsd", []))


d = json.load(open("scenes.json", encoding="utf-8"))
cmt = set(json.load(open("scenes_script.json", encoding="utf-8")).get("comments", {}).keys())
p = json.loads(Path("_plan.json").read_text(encoding="utf-8")) if Path("_plan.json").is_file() else {}
rot = {}
usedw = {}


def clipof(sid):
    return (p.get(str(sid), {}).get("clip") or {}).get("src")


def assign_one(sid, subj, motion=False):
    clips = clips_for(subj); need = wd(sid)
    nb = {clipof(sid - 1), clipof(sid + 1)}
    idx = rot.get(subj, 0)
    order = clips[idx % len(clips):] + clips[:idx % len(clips)]
    chosen, st = None, 0.3
    for stem in order:
        if stem in nb:
            continue
        s2, sc = build.pick_window(stem, need, usedw.get(stem, []), thr=0.25)
        if s2 is not None:
            chosen, st = stem, s2; break
    if chosen is None:
        for stem in order:
            s2, sc = build.pick_window(stem, need, [], thr=0.3)
            if s2 is not None:
                chosen, st = stem, s2; break
    if chosen is None:
        chosen, st = order[0], 0.3
    rot[subj] = idx + 1
    usedw.setdefault(chosen, []).append((st, st + need))
    p[str(sid)] = {"kind": "motion" if motion else "footage", "subj": subj,
                   "clip": {"src": chosen, "start": round(float(st), 2), "len": round(need, 2), "speed": 1.0, "thr": "pin"}}


for s in d["scenes"]:
    if s["media"]["type"] == "footage":
        assign_one(s["id"], s["media"].get("subj", "korea_tesla"))
for s in d["scenes"]:
    if s["media"]["type"] == "motion":
        assign_one(s["id"], s["media"].get("subj", "korea_tesla"), motion=True)

Path("_plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
print("배정 완료 · 소스 %d편 사용" % len(set((v.get("clip") or {}).get("src") for v in p.values() if v.get("clip"))))
print(Counter((v.get("clip") or {}).get("src") for v in p.values() if v.get("clip")).most_common(5))
