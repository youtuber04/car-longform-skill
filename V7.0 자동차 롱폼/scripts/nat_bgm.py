# -*- coding: utf-8 -*-
"""충돌시험 원본 소리 구간(natsound)의 '무음 슬로모션'에만 웅장한 배경음악을 깐다 (사용자 지시 2026-11-03).
IIHS 같은 충돌시험 영상은 충돌 뒤 슬로모션 다시보기가 거의 무음이라 밋밋하다 →
인터스텔라풍(파이프오르간 화음 + 잔잔한 반복음 + 낮은 저음, 느린 4초 화음)의 배경음악을 '직접 합성'해서
원본 소리가 조용한 곳에서만 들리게 하고, 충돌음이 나는 순간엔 자동으로 줄인다(덕킹).
- 음악은 numpy 로 처음부터 만든다(저작권 없음, 비용 없음). 한 번 만들면 assets/bgm_slowmo/slowmo_organ.wav 재사용.
- 클립마다 음악의 다른 지점을 이어서 쓴다(매번 같은 첫 부분이 반복되지 않게).
- 원본 natsound wav 는 audio/_nat_orig/ 에 보관하고, 섞은 결과를 같은 이름으로 덮어쓴다(다시 돌리면 원본에서 다시 섞음).
- test_sound_breaks.py 를 다시 돌리면 natsound wav 가 새로 만들어지므로, 그 뒤에 이 스크립트를 다시 돌린다.
사용: python nat_bgm.py OUT [--level -24] [--remake]
"""
import argparse
import json
import shutil
import wave
from pathlib import Path

import numpy as np

SK = Path(__file__).resolve().parent.parent
BGM = SK / "assets" / "bgm_slowmo" / "slowmo_organ.wav"
SR = 24000


def note(n):  # MIDI → Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def organ(freq, dur, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    # 16' 8' 4' 2⅔' 2' 스톱 느낌의 배음 + 아주 작은 디튠(합창감)
    parts = [(0.5, 0.35), (1, 1.0), (2, 0.55), (3, 0.22), (4, 0.18), (6, 0.07), (8, 0.05)]
    s = np.zeros_like(t)
    for m, a in parts:
        for det in (-0.6, 0.0, 0.6):
            s += a * np.sin(2 * np.pi * (freq * m + det) * t + np.random.rand() * 6.28)
    att, rel = min(1.6, dur * 0.4), min(1.8, dur * 0.45)
    env = np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel)
    return s * env


def make_bgm(path, minutes=4.0):
    np.random.seed(7)
    total = int(minutes * 60 * SR)
    out = np.zeros(total)
    # 느린 화음 진행(A단조): Am - F - C - G - Am - F - Em - E  (4초씩, 32초 한 바퀴)
    prog = [[57, 60, 64], [53, 57, 60], [48, 55, 60], [55, 59, 62], [57, 60, 64], [53, 57, 65], [52, 55, 59], [52, 56, 59]]
    bass = [45, 41, 36, 43, 45, 41, 40, 40]
    ch, pos, k = 4.0, 0, 0
    while pos < total:
        n = int(ch * SR)
        seg = np.zeros(n + int(2 * SR))
        c = prog[k % 8]
        for m in c:
            w = organ(note(m), ch + 2.0)
            seg[:len(w)] += w * 0.16
        bw = organ(note(bass[k % 8] - 12), ch + 2.0)
        seg[:len(bw)] += bw * 0.12
        e = min(total, pos + len(seg))
        out[pos:e] += seg[:e - pos]
        # 잔잔한 반복음(8분음 0.5초): 화음 구성음 위아래 왕복, 32초마다 조금씩 커졌다 작아짐
        arp = [c[2] + 12, c[0] + 24, c[1] + 12, c[0] + 24]
        for j in range(int(ch / 0.5)):
            f = note(arp[j % 4]); d = 0.9
            t = np.arange(int(d * SR)) / SR
            p = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.2) * np.minimum(1, t / 0.01)
            s0 = pos + int(j * 0.5 * SR); s1 = min(total, s0 + len(p))
            swell = 0.55 + 0.45 * np.sin(2 * np.pi * (pos / SR) / 64.0)
            out[s0:s1] += p[:s1 - s0] * 0.05 * swell
        pos += n
        k += 1
    # 공간감: 3초 지수감쇠 잡음 임펄스로 잔향(웨트 35%)
    ir_n = int(3.0 * SR)
    ir = np.random.randn(ir_n) * np.exp(-np.arange(ir_n) / SR * 2.2)
    ir /= np.sqrt((ir ** 2).sum())
    L = 1 << int(np.ceil(np.log2(total + ir_n)))
    wet = np.fft.irfft(np.fft.rfft(out, L) * np.fft.rfft(ir, L), L)[:total]
    mix = out * 0.65 + wet * 0.35
    mix /= np.sqrt((mix ** 2).mean()) / 10 ** (-20 / 20)
    mix = np.tanh(mix * 0.9)
    fade = int(3 * SR)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    path.parent.mkdir(parents=True, exist_ok=True)
    w = wave.open(str(path), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return mix


def read(p):
    w = wave.open(str(p)); sr = w.getframerate(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close()
    if ch == 2:
        a = a.reshape(-1, 2).mean(1)
    if sr != SR:
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a)
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir"); ap.add_argument("--level", type=float, default=-28.1, help="배경음악 최대 크기(dBFS RMS) — 사용자 확정값 -28.1 (2026-11-05, -22.1 에서 50퍼센트 더 줄임)")
    ap.add_argument("--remake", action="store_true")
    a = ap.parse_args()
    OUT = Path(a.out_dir).resolve()
    bgm = make_bgm(BGM) if (a.remake or not BGM.is_file()) else read(BGM)
    gmax = 10 ** (a.level / 20) / 10 ** (-20 / 20)
    D = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
    keep = OUT / "audio" / "_nat_orig"; keep.mkdir(exist_ok=True)
    off, n, quiet = 0, 0, 0.0
    win = int(SR * 0.05)
    for s in D["scenes"]:
        if not s.get("natsound"):
            continue
        p = OUT / s["audio"]; orig = keep / p.name
        if not orig.is_file():
            shutil.copy2(p, orig)
        x = read(orig)
        m = len(x) // win
        db = 20 * np.log10(np.sqrt((x[:m * win].reshape(m, win) ** 2).mean(1)) + 1e-9)
        # 조용할수록 크게: -45dB 이하면 최대, -30dB 이상(충돌음)이면 0
        g = np.clip((-30 - db) / 15, 0, 1)
        # 0.4초 부드럽게(올라갈 땐 천천히, 충돌음엔 빨리 내려감)
        sm = np.zeros_like(g); v = g[0]
        for i, gi in enumerate(g):
            v = v + (gi - v) * (0.25 if gi < v else 0.12); sm[i] = v
        env = np.repeat(sm, win); env = np.pad(env, (0, len(x) - len(env)), mode="edge")
        f = min(int(0.6 * SR), len(x) // 4)
        env[:f] *= np.linspace(0, 1, f); env[-f:] *= np.linspace(1, 0, f)
        seg = np.take(bgm, np.arange(off, off + len(x)), mode="wrap")
        off += len(x)
        y = np.clip(x + seg * env * gmax, -1, 1)
        w = wave.open(str(p), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((y * 32767).astype(np.int16).tobytes()); w.close()
        n += 1; quiet += (sm > 0.5).mean() * len(x) / SR
    print("슬로모션 배경음악: natsound %d곳 · 음악이 깔린 시간 약 %.0f초 · 음악 파일 %s" % (n, quiet, BGM))


if __name__ == "__main__":
    main()
