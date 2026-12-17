# -*- coding: utf-8 -*-
"""python _fixscenes.py 119,226,246  → 그 장면 구간을 badwin 에 넣고 재배정, 바뀐 클립·모션·그래프 파일 지움"""
import json, os, subprocess, sys
ids = [int(x) for x in sys.argv[1].split(",")]
p = json.load(open("_plan.json", encoding="utf-8")); b = json.load(open("_search/ban.json", encoding="utf-8"))
for i in ids:
    c = p[str(i)]["clip"]; b["badwin"].setdefault(c["src"], []).append([round(c["start"] - 1, 2), round(c["start"] + c["len"] + 1, 2)])
json.dump(b, open("_search/ban.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace("_plan.json", "_plan_prev.json")
r = subprocess.run([sys.executable, "build.py", "assign"], capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
print(r.stdout.strip().splitlines()[-3:])
a = json.load(open("_plan_prev.json", encoding="utf-8")); n = json.load(open("_plan.json", encoding="utf-8"))
empty = [k for k, v in n.items() if not v.get("chart") and not v.get("clip")]
ch = [int(k) for k, v in n.items() if not v.get("chart") and a.get(k, {}).get("clip") != v.get("clip")]
chc = [v["chart"] for k, v in n.items() if v.get("chart") and a.get(k, {}).get("bg") != v.get("bg")]
for k in ch:
    for f in ("footage/s%03d.mp4" % k, "footage/mbg_%03d.mp4" % k):
        if os.path.exists(f): os.remove(f)
for c in chc:
    for f in os.listdir("charts"):
        if f.startswith(c + "_"): os.remove("charts/" + f)
open("_redo_motion.txt", "w").write(",".join(str(k) for k in ch if n[str(k)]["kind"] == "motion"))
print("빈", empty, "바뀐", ch, "모션", open("_redo_motion.txt").read(), "그래프", chc)
