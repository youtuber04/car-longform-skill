# -*- coding: utf-8 -*-
"""대본 ↔ 타겟 유튜브 자막 유사도 검사 (사용자 규칙 2026-11-23: 유사도 10% 이상 금지).
사용: python script_similarity.py OUT <유튜브주소 또는 .vtt> [--max 10]
 - 대본: OUT/scenes_script.json(없으면 scenes.json)의 narration
 - 타겟 자막: yt-dlp 로 ko 자동자막을 OUT/_target/ 에 받는다
 - 지표 ① 글자 5-gram 겹침: 우리 대본 5-gram 중 타겟에도 있는 비율(공백·문장부호 제거)
   ② 문장 유사: 우리 문장마다 타겟 문장 중 가장 비슷한 것(difflib) 0.5 이상이면 '비슷한 문장'
 - 최종 유사도 = max(①, ② 비율). 10% 이상이면 [중단] + 비슷한 문장 목록 → 그 문장을 새로 쓴다."""
import sys, os, re, json, glob, subprocess, difflib, argparse

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("target"); ap.add_argument("--max", type=float, default=10.0); ap.add_argument("--script", help="대본 .py(S=[(문장,파트)]) — TTS 전에 검사할 때")
a = ap.parse_args()


def norm(s):
    return re.sub(r"[^0-9A-Za-z가-힣%]", "", s)


def load_script(out):
    if a.script:
        import importlib.util
        sp = importlib.util.spec_from_file_location("sc", a.script); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        return [t for t, *_ in m.S]
    for f in ("scenes_script.json", "scenes.json"):
        p = os.path.join(out, f)
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf8"))
            return [s.get("narration", "") for s in d["scenes"] if s.get("narration")]
    sys.exit("대본 파일 없음")


def load_vtt(t, out):
    if t.endswith(".vtt"):
        files = [t]
    else:
        dd = os.path.join(out, "_target"); os.makedirs(dd, exist_ok=True)
        subprocess.run([sys.executable, "-m", "yt_dlp", "--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "ko.*,ko",
                        "-o", os.path.join(dd, "%(id)s.%(ext)s"), t], capture_output=True)
        files = sorted(glob.glob(os.path.join(dd, "*.vtt")))
        if not files:
            sys.exit("타겟 자막을 받지 못함: " + t)
    lines, seen = [], set()
    for f in files[:1]:
        for l in open(f, encoding="utf8"):
            l = re.sub(r"<[^>]+>", "", l).strip()
            if not l or "-->" in l or l.startswith(("WEBVTT", "Kind:", "Language:")) or l in seen:
                continue
            seen.add(l); lines.append(l)
    return lines


ours = load_script(a.out)
tgt = load_vtt(a.target, a.out)
T = norm(" ".join(tgt))
tg = {T[i:i + 5] for i in range(len(T) - 4)}
O = norm(" ".join(ours))
og = [O[i:i + 5] for i in range(len(O) - 4)]
gram = 100.0 * sum(g in tg for g in og) / max(1, len(og))

# 타겟 문장: 자막 줄을 2줄씩 이어 비교 창으로
tw = [norm(tgt[i] + (tgt[i + 1] if i + 1 < len(tgt) else "")) for i in range(len(tgt))]
sim = []
for s in ours:
    n = norm(s)
    if len(n) < 6:
        continue
    best, bt = 0, ""
    for w in tw:
        r = difflib.SequenceMatcher(None, n, w).ratio()
        if r > best:
            best, bt = r, w
    if best >= 0.5:
        sim.append((round(best, 2), s, bt))
sent = 100.0 * len(sim) / max(1, len(ours))
score = max(gram, sent)
print("글자 5-gram 겹침 %.1f%% · 비슷한 문장 %d/%d (%.1f%%) → 유사도 %.1f%%" % (gram, len(sim), len(ours), sent, score))
for r, s, t in sorted(sim, reverse=True)[:30]:
    print("  %.2f | %s\n       ↔ %s" % (r, s, t))
json.dump({"gram": gram, "sent": sent, "score": score, "similar": sim}, open(os.path.join(a.out, "_similarity.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
if score >= a.max:
    print("[중단] 유사도 %.1f%% ≥ %.0f%% — 위 문장을 새로 쓰고 다시 검사" % (score, a.max)); sys.exit(1)
print("통과 (기준 %.0f%% 미만)" % a.max)
