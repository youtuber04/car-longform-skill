# -*- coding: utf-8 -*-
"""V3.0 PiP 모드 — TTS 뒤 조립 준비.
python build_final.py "OUT" prep    → pip 배정·합성, 모션 배경 클립(mbg_NNN), 원본 소리 장면(+ _nat_ko.json 번역 자막) 끼운 scenes.json
                                      (TTS 원본은 scenes_tts.json 에 보관 — prep 은 항상 여기서 새로 만든다)
python build_final.py "OUT" audio   → (wb_audio·sfx_calm 뒤) 장면마다 원본 소리 바닥(kind bed) + 영상 전체 배경음악(kind music)

소리 기준(사용자 지시 2026-11-08):
  - 원본 소리는 내레이션 아래 내내 작게(BED_VOL 0.20, 원본 -18 LUFS 기준) — 저작권 회피 + 현장감
  - 결정적 순간(natsound)은 내레이션 멈추고 원본 소리 그대로
  - 배경음악은 원본 소리 구간 포함 **영상 전체**에, 볼륨 30%(MUSIC_VOL 0.30)
  - 배경음악 = **구글 제미나이 음악**(Suno 금지 — 사용자 지시 2026-11-08). OUT/_bgm/bgm_1.mp3 … (gemini_bgm_collect.py 로 모음)
    곡마다 앞뒤 조용한 부분(제미나이 곡 끝 2.5~7초 페이드)을 잘라 4초 등전력 디졸브로 잇는다. 모자라면 처음 곡부터 다시 이어 붙이되
    경고를 낸다(제미나이에서 더 만드는 게 원칙). 섞은 뒤 0.5초 음량이 중앙값보다 20dB 넘게 떨어지는 '구멍'이 있으면 멈춘다
"""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pip as P  # noqa: E402

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
SR = 24000
BED_VOL = 0.20
MUSIC_VOL = 0.30


def wav_dur(p):
    w = wave.open(str(p)); d = w.getnframes() / float(w.getframerate()); w.close(); return d


def write_wav(p, a):
    w = wave.open(str(p), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def read_wav(p):
    w = wave.open(str(p)); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close(); return a


def prep(OUT):
    sp = OUT / "scenes.json"; bk = OUT / "scenes_tts.json"
    if not bk.is_file():
        shutil.copy2(sp, bk)
    P.init(OUT); P.assign()
    items = json.loads((OUT / "pip_map.json").read_text(encoding="utf-8"))
    base = json.loads(bk.read_text(encoding="utf-8"))
    byid = {s["id"]: s for s in base["scenes"]}
    mot = {s["id"] for s in base["scenes"] if (s.get("media") or {}).get("type") == "motion"}
    P.render(4, skip_ids=mot)
    ko = json.loads((OUT / "_nat_ko.json").read_text(encoding="utf-8")) if (OUT / "_nat_ko.json").is_file() else {}
    out = []
    for it in items:
        if it["kind"] == "nat":
            out.append({"id": 1000 + it["nat"], "narration": "", "natsound": True, "test": it["test"],
                        "audio": "audio/nat_%02d.wav" % it["nat"], "media": {"type": "footage", "src": "footage/nat_%02d.mp4" % it["nat"]},
                        "src_win": [it["a"], it["b"]], "subs": ko.get(str(it["nat"]), [])})
            continue
        s = dict(byid[it["id"]]); s["src_win"] = [it["a"], it["b"]]
        if it["id"] in mot:   # 모션은 작은 창 대신 전체 화면 배경용 원본 구간(테두리 잘라 확대)
            bg = OUT / "footage" / ("mbg_%03d.mp4" % it["id"])
            if not bg.is_file():
                pre = P.sponsor_pre(it["a"]); bc = P.detect_border(it, pre)
                if bc:
                    pre += "crop=iw*%g:ih*%g:iw*%g:ih*%g," % (bc[2], bc[3], bc[0], bc[1])
                subprocess.run([FF, "-v", "error", "-y", "-ss", str(it["a"]), "-t", str(it["b"] - it["a"]), "-i", str(P.SRC),
                                "-vf", pre + "setpts=PTS/%s,scale=1920:1080,fps=30,format=yuv420p" % it.get("speed", 1.0), "-an",
                                "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", str(bg)], check=True)
            s["media"] = dict(s["media"], bg="footage/" + bg.name, bg_start=0, src="media/%02d_motion.mp4" % it["id"])
        else:
            s["media"] = {"type": "footage", "src": "footage/p%03d.mp4" % it["id"]}
        out.append(s)
    base["scenes"] = out
    sp.write_text(json.dumps(base, ensure_ascii=False, indent=2), encoding="utf-8")
    print("장면 %d (원본 소리 %d)" % (len(out), sum(1 for s in out if s.get("natsound"))))


def audio(OUT):
    P.init(OUT)
    (OUT / "_bed").mkdir(exist_ok=True)
    full = OUT / "_bed" / "src_full.wav"
    if not full.is_file():
        subprocess.run([FF, "-v", "error", "-y", "-i", str(P.SRC), "-vn", "-ac", "1", "-ar", str(SR),
                        "-af", "loudnorm=I=-18:TP=-2:LRA=15", str(full)], check=True)
    a = read_wav(full)
    sp = OUT / "scenes.json"; d = json.loads(sp.read_text(encoding="utf-8"))
    total = 0.0
    for s in d["scenes"]:
        dur = wav_dur(OUT / s["audio"]); total += dur
        s["sfx"] = [e for e in (s.get("sfx") or []) if e.get("kind") not in ("bed", "music")]
        if s.get("natsound"):
            continue
        st = int(s["src_win"][0] * SR); seg = a[st:st + int(dur * SR)].copy()
        f = int(0.12 * SR)
        if len(seg) > 2 * f:
            seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        p = OUT / "_bed" / ("bed_%04d.wav" % s["id"]); write_wav(p, seg)
        s["sfx"].append({"src": "_bed/" + p.name, "at": 0, "volume": BED_VOL, "kind": "bed"})
    tracks = []
    files = sorted((OUT / "_bgm").glob("bgm_*.mp3"), key=lambda p: int(p.stem.split("_")[1]))
    for src in files:
        t = OUT / "_bed" / ("m_%s.wav" % src.stem)
        subprocess.run([FF, "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SR), "-af", "loudnorm=I=-16:TP=-2:LRA=11", str(t)], check=True)
        x = read_wav(t)
        fr = int(0.1 * SR); rms = np.array([np.sqrt(np.mean(x[i:i + fr] ** 2) + 1e-12) for i in range(0, len(x) - fr, fr)])
        thr = np.median(rms) * 0.1   # 중앙값보다 20dB 아래 = 조용한 앞뒤
        loud = np.where(rms > thr)[0]
        if len(loud):
            x = x[loud[0] * fr:(loud[-1] + 1) * fr]
        tracks.append(x)
    if not tracks:
        raise SystemExit("배경음악 없음: 제미나이에서 만들어 gemini_bgm_collect.py 로 OUT/_bgm/bgm_N.mp3 에 모은다")
    xf = 4 * SR; need = int((total + 1) * SR); m = np.zeros(0, np.float32); k = 0
    if sum(len(t) - xf for t in tracks) < need:
        print("[경고] 제미나이 곡 합계 %.1f분 < 영상 %.1f분 — 제미나이에서 더 만들 것(지금은 처음 곡부터 다시 이어 붙임)" % (sum(map(len, tracks)) / SR / 60, total / 60))
    th = np.linspace(0, np.pi / 2, xf)
    while len(m) < need:
        tr = tracks[k % len(tracks)].copy(); k += 1
        if len(m) == 0:
            m = tr; continue
        m[-xf:] = m[-xf:] * np.cos(th) + tr[:xf] * np.sin(th)   # 등전력 디졸브
        m = np.concatenate([m, tr[xf:]])
    m = m[:need]
    h = SR // 2; seg = np.array([np.sqrt(np.mean(m[i:i + h] ** 2) + 1e-12) for i in range(SR, len(m) - 5 * SR, h)])
    holes = np.where(seg < np.median(seg) * 0.1)[0]
    if len(holes):
        raise SystemExit("배경음악 구멍(20dB 이상 꺼짐) %d곳 — 첫 위치 %.1f초. 곡 순서·자르기를 고친다" % (len(holes), 1 + holes[0] * 0.5))
    fo = 4 * SR; m[-fo:] *= np.linspace(1, 0, fo); m[:SR] *= np.linspace(0, 1, SR)
    write_wav(OUT / "_bed" / "music_full.wav", m)
    d["scenes"][0]["sfx"].append({"src": "_bed/music_full.wav", "at": 0, "volume": MUSIC_VOL, "kind": "music"})   # kind 에 'bgm' 넣으면 assemble 이 건너뜀
    sp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("원본 소리 바닥·배경음악 OK (%.1f분, 제미나이 %d곡 · %d번 이어 붙임, 배경음악 %.0f%%)" % (total / 60, len(tracks), k, MUSIC_VOL * 100))


if __name__ == "__main__":
    {"prep": prep, "audio": audio}[sys.argv[2]](Path(sys.argv[1]).resolve())
