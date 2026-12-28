# -*- coding: utf-8 -*-
"""대본 문장 ↔ 화면 맞춤 배정 (V9.0 핵심, 2026-12-20 사용자 지적 "대본에 매칭된 영상 소스가 거의 다 안 맞아").
_scene_visual.json : {장면id: "영어 화면 묘사 | 다른 묘사"}  (문장이 말하는 '눈에 보이는 것')
_search/clipemb/<stem>.npy : 1초마다 CLIP 임베딩 (_clip_index.py)
각 장면마다 모든 소스·모든 구간을 CLIP 글-그림 유사도로 점수 매겨 가장 맞는 구간을 고른다.
제외: ban·badwin·range 밖·앞뒤 끝·움직임 작은 구간(정지)·얼굴/글자 화면이 묘사보다 더 닮은 구간·이미 쓴 구간·바로 앞 장면과 같은 소스.
python _match_assign.py [--report]   → _plan.json (motion 장면 배경 포함) + _match_report.txt(장면별 1~3위)
"""
import glob, json, math, os, sys, wave
import numpy as np, torch, open_clip

OUT = os.path.dirname(os.path.abspath(__file__)); os.chdir(OUT)
VIS = json.load(open("_scene_visual.json", encoding="utf-8"))
BAN = json.load(open("_search/ban.json", encoding="utf-8"))
INFO = json.load(open("_search/src_info.json", encoding="utf-8"))
ban = set(BAN["ban"])
sc = json.load(open("scenes.json", encoding="utf-8"))["scenes"]

model, _, _ = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k"); model.eval()
tok = open_clip.get_tokenizer("ViT-B-32")


def txt(qs):
    with torch.no_grad():
        e = model.encode_text(tok(["a photo of " + q for q in qs])).float()
    return (e / e.norm(dim=-1, keepdim=True)).numpy()


NEG = txt(["a close-up of a person's face", "a person talking to the camera", "a title screen with large text and a logo", "a black screen", "a crowd of people", "a printed poster or document with diagrams and text"])
TF = json.load(open("_search/tfmask.json", encoding="utf-8")) if os.path.isfile("_search/tfmask.json") else {}   # 1초별 큰 글자·얼굴(_textface_mask.py)
EMB, MOT = {}, {}
for f in glob.glob("_search/clipemb/*.npy"):
    s = os.path.basename(f)[:-4]
    if s in ban or not os.path.isfile("source/%s.mp4" % s) or s not in INFO:
        continue
    EMB[s] = np.load(f).astype(np.float32); MOT[s] = np.array(INFO[s].get("motion") or [0] * len(EMB[s]))


def wd(sid):
    w = wave.open("audio/%02d.wav" % sid); x = w.getnframes() / w.getframerate(); w.close(); return x


ONLY_FOR = json.load(open("_only_for.json", encoding="utf-8")) if os.path.isfile("_only_for.json") else {}   # 접두어 -> 이 장면에만 허용(다른 브랜드 차 등)
ONLY_FOR = {k: set(v) for k, v in ONLY_FOR.items()}
used = {}   # stem -> [(s,e)]
DUPG = json.load(open("_search/dupgroup.json")) if os.path.isfile("_search/dupgroup.json") else {}   # 같은 광고 다른 id 묶음
gk = lambda s: DUPG.get(s, s)
uses = {}
plan, report = {}, []
prev = None
FIRST = set(json.load(open("_first.json"))) if os.path.isfile("_first.json") else set()   # 화면이 드문 장면 먼저 배정
# V9.0 (2026-12-20 사용자 지시 "같은 소스 영상 한 번 이상 사용하지 말고 … 애매한 소스는 BYD 공식 광고")
MAXUSE = int(os.environ.get("MAXUSE", "1"))                     # 소스 한 편은 한 장면만
ADBONUS = float(os.environ.get("ADBONUS", "0.04"))              # 나라별 BYD 공식 광고(bydad__) 우선
BRANDP = os.environ.get("BRANDP", "byd")                        # 주제 브랜드 소스 접두어(byd__ + bydad__)
EVID = set(json.load(open("_evidence.json", encoding="utf-8"))) if os.path.isfile("_evidence.json") else set()   # 캡처 카드로 덮일 장면
BRANDONLY = set(json.load(open("_brand_only.json"))) if os.path.isfile("_brand_only.json") else set()        # 주제 브랜드 소스만 쓸 장면
for s in sorted(sc, key=lambda x: (str(x["id"]) not in FIRST, x["id"])):
    sid = s["id"]; kind = "motion" if s["media"]["type"] == "motion" else "footage"
    q = [x.strip() for x in VIS[str(sid)].split("|")]
    T = txt(q); need = wd(sid); n = int(math.ceil(need)) + 1
    for NEGTOL, MINMOT, RE in ((0.15, 0.9, 0), (0.5, 0.5, 0), (1.0, 0.3, 0), (0.5, 0.5, 1), (1.0, 0.2, 3)):
        cands = []
        for stem, E in EMB.items():
            nb = {(plan.get(str(sid + k)) or {}).get("clip", {}).get("src") for k in (-1, 1)}
            ev = str(sid) in EVID
            if not ev and uses.get(gk(stem), 0) >= MAXUSE + RE:
                continue
            if str(sid) in BRANDONLY and not stem.startswith(BRANDP):
                continue
            if stem in nb or any(stem.startswith(k) and sid not in ok for k, ok in ONLY_FOR.items()):
                continue
            d = INFO[stem]["dur"]; r = BAN.get("range", {}).get(stem)
            lo, hi = (d * r[0], d * r[1]) if r else (max(2.0, d * 0.04), d * 0.92 - 2)
            bad = [tuple(x) for x in BAN.get("badwin", {}).get(stem, [])] + used.get(stem, [])
            pos = (E @ T.T).max(1); neg = (E @ NEG.T).max(1); mot = MOT[stem]
            badsec = np.zeros(len(E) + 2, bool)
            for x in TF.get(stem, {}).get("text", []) + TF.get(stem, {}).get("face", []):
                if x < len(badsec): badsec[x] = True
            best = None
            for t0 in range(int(math.ceil(lo)), int(hi - need) + 1):
                t1 = t0 + need
                if any(not (t1 <= a or t0 >= b) for a, b in bad):
                    continue
                if badsec[t0:int(math.ceil(t1)) + 1].any():   # 큰 글자·얼굴 있는 초 포함 금지
                    continue
                p = pos[t0:t0 + n]; g = neg[t0:t0 + n]; m = mot[t0:t0 + n]
                if len(p) < n - 1 or len(m) == 0:
                    continue
                if float(np.percentile(m, 20)) < MINMOT or (g > p + 0.01).mean() > NEGTOL:
                    continue
                v = float(p.mean()) + 0.25 * float(p.min()) - 0.006 * uses.get(gk(stem), 0) + (ADBONUS if stem.startswith("bydad__") else 0)
                if best is None or v > best[0]:
                    best = (v, t0)
            if best:
                cands.append((best[0], stem, best[1]))
        if cands:
            break
    cands.sort(reverse=True)
    v, stem, t0 = cands[0]
    if str(sid) not in EVID:
        used.setdefault(stem, []).append((t0 - 1, t0 + need + 1)); uses[gk(stem)] = uses.get(gk(stem), 0) + 1
    prev = stem
    plan[str(sid)] = {"kind": kind, "subj": s["media"].get("subj", "byd"),
                      "clip": {"src": stem, "start": float(t0), "len": round(need, 2), "speed": 1.0, "thr": "pin"}}
    report.append("%d %s | %s\n   1위 %.3f %s %d / " % (sid, s["narration"][:40], q[0][:60], v, stem, t0)
                  + " / ".join("%.3f %s %d" % c for c in cands[1:4]))
plan = {k: plan[k] for k in sorted(plan, key=int)}
json.dump(plan, open("_plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open("_match_report.txt", "w", encoding="utf-8").write("\n".join(report))
print("배정", len(plan), "· 소스", len(uses), "편 · 가장 많이 쓴", sorted(uses.items(), key=lambda x: -x[1])[:5])
