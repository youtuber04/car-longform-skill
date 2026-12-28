# -*- coding: utf-8 -*-
"""같은 광고를 다른 나라 채널이 다시 올린 '겉모습이 같은 소스'를 묶는다 → _search/dupgroup.json {stem: 대표stem}
두 소스의 1초 CLIP 임베딩 중 서로 아주 닮은(cos≥0.93) 초가 짧은 쪽의 40% 이상이면 같은 광고로 본다.
(2026-12-20 BYD 편: 118/119·90/113·46/94·110/112 처럼 id 만 다르고 화면이 같은 광고가 연달아 나옴)"""
import glob, json, os
import numpy as np
E = {}
for f in glob.glob("_search/clipemb/*.npy"):
    a = np.load(f).astype(np.float32)
    if len(a) == 0: continue
    E[os.path.basename(f)[:-4]] = a / np.linalg.norm(a, axis=1, keepdims=True)
ks = sorted(E); par = {k: k for k in ks}
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
# 빠른 거르기: 평균 임베딩이 닮은 쌍만 자세히
M = np.stack([E[k].mean(0) / np.linalg.norm(E[k].mean(0)) for k in ks]); S = M @ M.T
n = 0
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        if S[i, j] < 0.85: continue
        A, B = E[ks[i]], E[ks[j]]
        if len(A) > len(B): A, B = B, A
        if ((A @ B.T).max(1) >= 0.93).mean() >= 0.4:
            par[find(ks[j])] = find(ks[i]); n += 1
G = {k: find(k) for k in ks if find(k) != k or any(find(o) == k and o != k for o in ks)}
json.dump(G, open("_search/dupgroup.json", "w"), indent=0)
from collections import Counter
c = Counter(G.values()); print("같은 광고 쌍", n, "· 묶음", len(c), "· 묶인 소스", len(G))
