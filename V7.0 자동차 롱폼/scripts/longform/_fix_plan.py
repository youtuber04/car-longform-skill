# 지정 장면만 다른 소스로 교체 (badsrc 는 이번 교체에서 제외, 소스당 3회·GAPX 장면 간격 유지)
import json, sys, collections, os
sys.argv = ["build.py", "x"]
import build as B
P = json.load(open("_plan.json", encoding="utf-8"))
FIX = json.loads(open("_fix.json", encoding="utf-8").read())   # {장면: 주제풀}
BAD = set(json.loads(open("_badsrc.json", encoding="utf-8").read()))
GAPX = int(os.environ.get("GAPX", "12"))
pools = B.pools()
SC = {s["id"]: s for s in json.load(open("scenes_tts.json", encoding="utf-8"))["scenes"]}
def uses():
    c = collections.Counter(); w = collections.defaultdict(list); at = collections.defaultdict(list)
    for k, v in P.items():
        cl = v.get("clip")
        if cl: c[cl["src"]] += 1; w[cl["src"]].append((cl["start"], cl["start"] + cl["len"])); at[cl["src"]].append(int(k))
    return c, w, at
for k, subjs in FIX.items():
    c, w, at = uses(); cur = P[k].get("clip") or {"src": None, "len": round(B.wav_dur(SC[int(k)]["audio"]) + 0.9, 2)}; need = cur["len"]; i = int(k)
    best = None
    subj = subjs
    for s in [x for sb in (subjs if isinstance(subjs, list) else [subjs]) for x in pools.get(sb, [])]:
        if s in BAD or s == cur["src"] or c[s] >= 10 or any(abs(i - j) < GAPX for j in at[s]):
            continue
        st, sc = B.pick_window(s, need, w[s])
        if st is not None and (best is None or sc > best[2]):
            best = (s, st, sc)
    if not best:
        print("실패", k, subj); continue
    P[k]["clip"] = {"src": best[0], "start": round(best[1], 2), "len": need, "speed": 1.0, "thr": 0.15}
    print(k, cur["src"], "→", best[0], best[1])
json.dump(P, open("_plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
