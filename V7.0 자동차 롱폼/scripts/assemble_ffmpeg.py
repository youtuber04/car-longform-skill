# -*- coding: utf-8 -*-
"""ffmpeg 최종 조립(Remotion 컴포지터 우회 — 2026-10-24 GLC 에서 검증한 방식).
모션 mp4 이어붙이기 + TTS/효과음 numpy 믹스 + ASS 카라오케 자막(흰 알약·남색 글자·파랑 강조) 번인.
  python assemble.py           → _asm/ 에 재료 만들고 final.mp4 렌더
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import venc  # NVENC(GPU) 우선, 안 되면 libx264
import hashlib
import json
import os
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

import sys
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
WORK = OUT / "_asm"
WORK.mkdir(exist_ok=True)
FF = os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe")
# 글꼴은 반드시 스킬 폴더의 Pretendard(없으면 ffmpeg 가 다른 글꼴로 바꿔 자막 모양이 달라진다)
FONTDIR = str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard")
assert Path(FONTDIR, "Pretendard-Bold.otf").is_file(), "자막 글꼴 없음: " + FONTDIR
SR = 24000
from PIL import ImageFont as _IF
_SUBF = _IF.truetype(str(Path(FONTDIR, "Pretendard-Bold.otf")), 58)   # 자막 폭을 실제 글꼴로 잰다
MAXW = 1920 - 2 * 70 - 40   # 한 줄 자막 최대 폭(px) — 좌우 여백 70 + 알약 여백
MAXC = 30   # 자막 한 줄 최대 글자(넘으면 균형 있게 2줄로 나눠 문장 전체를 한 번에 보여준다 — 2026-11-15)

d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8"))
scenes = d["scenes"]
W, H = 1920, 1080


def wav_read(p):
    w = wave.open(str(p), "rb")
    n, sr, ch = w.getnframes(), w.getframerate(), w.getnchannels()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    return (a.reshape(-1, 2).mean(axis=1) if ch == 2 else a), sr


durs = []
for s in scenes:
    w = wave.open(str(OUT / s["audio"]))
    durs.append(w.getnframes() / float(w.getframerate()))
    w.close()
starts = [0.0]
for x in durs[:-1]:
    starts.append(starts[-1] + x)
total = sum(durs)
print("씬 %d / 총 %.2f분" % (len(scenes), total / 60))

# 0) 이어붙일 클립 형식 통일: HEVC 10비트가 섞이면 concat 이 그 장면을 첫 프레임에 멈춘 화면으로 만든다(2026-10-25 실제 사고)
FP = FF.replace("ffmpeg.exe", "ffprobe.exe")
for s in scenes:
    p = OUT / s["media"]["src"]
    c = subprocess.run([FP, "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name,pix_fmt",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip()
    if not c.startswith("h264,yuv420p"):
        tmp = p.with_suffix(".h264.mp4")
        subprocess.run([FF, "-v", "error", "-y", "-i", str(p), *venc.args("cut"),
                        "-r", "30", "-video_track_timescale", "15360", "-an", str(tmp)], check=True)
        tmp.replace(p)
        print("형식 통일:", p.name, c)

# 1) 영상 목록 — 장면마다 '정확한 프레임 수'로 미리 잘라 이어붙인다(2026-11-01).
#    예전처럼 concat 의 outpoint 로 자르면 장면마다 몇 ms 씩 짧아져 456장면 영상에서 화면이 소리보다 2.5초 앞서 나갔고
#    (뒤로 갈수록 자막·내레이션과 화면이 어긋남) -shortest 때문에 마지막 2.5초 소리가 잘렸다.
#    장면 i 의 프레임 수 = round(누적 끝 × FPS) − round(누적 시작 × FPS) → 소리와 영상이 끝까지 1/60초 안에서 맞는다.
FPS = 30
VDIR = WORK / "v"; VDIR.mkdir(exist_ok=True)
bounds = [int(round(x * FPS)) for x in starts] + [int(round(total * FPS))]
nfs = [bounds[i + 1] - bounds[i] for i in range(len(scenes))]


def cut(i):
    s, nf = scenes[i], nfs[i]
    p = OUT / s["media"]["src"]
    o = VDIR / ("%04d_%s_%d.mp4" % (i, hashlib.md5(s["media"]["src"].encode()).hexdigest()[:6], nf))
    if o.is_file() and o.stat().st_mtime >= p.stat().st_mtime:
        return 0
    for old in VDIR.glob("%04d_*.mp4" % i):
        old.unlink()
    # 클립이 모자라면 마지막 프레임을 늘리지 않고(정지 화면 금지) 앞부분을 조금 느리게 → tpad 대신 setpts 로 늘린다
    d = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                             capture_output=True, text=True).stdout.strip() or 0)
    need = nf / FPS
    vf = "fps=%d,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1" % FPS
    if d and d < need:
        vf = ("setpts=PTS*%.5f," % (need / d * 1.01)) + vf
    subprocess.run([FF, "-v", "error", "-y", "-i", str(p), "-vf", vf, "-frames:v", str(nf), "-an",
                    *venc.args("cut"),
                    "-video_track_timescale", "15360", str(o)], check=True)
    return 1


from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as ex:
    n_new = sum(ex.map(cut, range(len(scenes))))
print("장면 영상 프레임 맞춤: 새로 %d개 / 전체 %d개 (총 %d프레임 = %.2f초)" % (n_new, len(scenes), bounds[-1], bounds[-1] / FPS))
fl = WORK / "filelist.txt"
with open(fl, "w", encoding="utf-8") as f:
    for i in range(len(scenes)):
        k = hashlib.md5(scenes[i]["media"]["src"].encode()).hexdigest()[:6]
        f.write("file '%s'\n" % (VDIR / ("%04d_%s_%d.mp4" % (i, k, nfs[i]))).as_posix())

# 2) 오디오 믹스
mix = np.zeros(int(round(total * SR)) + SR, dtype=np.float32)
for i, s in enumerate(scenes):
    a, sr = wav_read(OUT / s["audio"])
    if sr != SR:
        a = np.interp(np.linspace(0, 1, int(len(a) * SR / sr)), np.linspace(0, 1, len(a)), a).astype(np.float32)
    st = int(round(starts[i] * SR))
    mix[st:st + len(a)] += a
cache = {}


def sfx(src):
    if src not in cache:
        tmp = WORK / ("_sfx_%d.wav" % len(cache))
        subprocess.run([FF, "-v", "error", "-y", "-i", str(OUT / src), "-ar", str(SR), "-ac", "1", str(tmp)], check=True)
        cache[src] = wav_read(tmp)[0]
    return cache[src]


n_sfx = 0
for i, s in enumerate(scenes):
    for ev in s.get("sfx") or []:
        if not ev.get("src") or "bgm" in str(ev.get("kind", "")):
            continue
        a = sfx(ev["src"]) * float(ev.get("volume", 0.3))
        st = int(round((starts[i] + float(ev.get("at", 0))) * SR))
        if st < len(mix):
            e = min(len(mix), st + len(a))
            mix[st:e] += a[:e - st]
            n_sfx += 1
pk = float(np.max(np.abs(mix))) or 1.0
if pk > 0.99:
    mix *= 0.99 / pk
(np.int16(np.clip(mix, -1, 1) * 32767)).tofile(WORK / "_audio.raw")
subprocess.run([FF, "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", str(WORK / "_audio.raw"),
                str(WORK / "_audio.wav")], check=True)
print("오디오 OK (효과음 %d개)" % n_sfx)
# 2-1) 음량 보정(-14 LUFS, 피크 -1.5dBTP)을 wav 단계에서 2패스로 → AAC 는 마지막 1번만 인코딩(여러 번 인코딩하면 목소리가 거칠어진다)
_r = subprocess.run([FF, "-hide_banner", "-i", str(WORK / "_audio.wav"), "-af",
                     "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace")
_m = json.loads(_r.stderr[_r.stderr.rfind("{"):_r.stderr.rfind("}") + 1])
subprocess.run([FF, "-v", "error", "-y", "-i", str(WORK / "_audio.wav"), "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:"
                "offset=%s:linear=true,aresample=48000" % (_m["input_i"], _m["input_tp"], _m["input_lra"],
                                                                   _m["input_thresh"], _m["target_offset"]),
                "-ar", "48000", str(WORK / "_audio_m.wav")], check=True)
print("음량 보정 OK (측정 %s LUFS → -14)" % _m["input_i"])


# 3) ASS 카라오케 자막
def t(x):
    return "%d:%02d:%05.2f" % (x // 3600, (x % 3600) // 60, x % 60)


def _subw(s):
    return _SUBF.getlength(s)


def _fit_split(p):
    """화면 폭을 넘는 조각만 균형 있게 나눈다(가장 넓은 조각이 가장 좁아지게) — 한 단어만 남는 꼬리 없음."""
    toks = p.split()
    for n in range(2, len(toks) + 1):
        best = {}

        def go(a, k):
            if (a, k) in best:
                return best[(a, k)]
            if k == 1:
                r = (_subw(" ".join(toks[a:])), [])
            else:
                r = (10 ** 9, [])
                for b in range(a + 1, len(toks) - k + 2):
                    sub = go(b, k - 1)
                    sc = max(_subw(" ".join(toks[a:b])), sub[0])
                    if sc < r[0]:
                        r = (sc, [b] + sub[1])
            best[(a, k)] = r
            return r
        sc, cuts = go(0, n)
        if sc <= MAXW:
            cuts = [0] + cuts + [len(toks)]
            return [" ".join(toks[cuts[j]:cuts[j + 1]]) for j in range(n)]
    return toks


def chunks(sent):
    """자막은 무조건 한 줄(사용자 지시 2026-11-15): 쉼표(뒤 띄어쓰기)에서 나눠 한 줄씩 차례로 보여 주고,
    쉼표가 없으면 문장 하나를 한 줄로 길게 둔다. 화면 폭(MAXW, 실제 글꼴 폭)을 넘을 때만 균형 있게 나눈다.
    숫자 속 쉼표(5,500)는 나누지 않고, 8자 미만 조각('2014년,')은 이웃 조각에 붙여 한 단어만 뜨는 일 없게 한다."""
    parts = [p.strip() for p in re.split(r"(?<=,)\s+", sent) if p.strip()]
    merged = []
    for p in parts:
        if merged and len(merged[-1]) < 8:
            merged[-1] += " " + p
        else:
            merged.append(p)
    if len(merged) > 1 and len(merged[-1]) < 8:
        tail = merged.pop()
        merged[-1] += " " + tail
    out = []
    for p in merged:
        out.extend([p] if _subw(p) <= MAXW else _fit_split(p))
    return out


ev = []
labels, natsubs, badges = [], [], []
for i, s in enumerate(scenes):
    if s.get("badge"):   # 왼쪽 위 상시 표시(예: 배터리 종류 — 2026-11-15), 같은 글이 이어지면 한 줄로 합침
        if badges and badges[-1][2] == s["badge"] and abs(badges[-1][1] - starts[i]) < 0.05:
            badges[-1] = (badges[-1][0], starts[i] + durs[i], s["badge"])
        else:
            badges.append((starts[i], starts[i] + durs[i], s["badge"]))
    if s.get("natsound"):   # 실험 원본 소리 구간(test_sound_breaks.py): 자막 없이 왼쪽 위 라벨만
        if s.get("label"):
            labels.append((starts[i] + 0.15, starts[i] + durs[i] - 0.1, s["label"]))
        for a, b, x in s.get("subs") or []:   # 원본 말소리 한국어 번역(test_sound_breaks.py 가 _nat_ko.json 에서 붙임)
            _ps = chunks(x); _a0, _b0 = starts[i] + a, starts[i] + min(b, durs[i]); _tl = sum(len(q) for q in _ps) or 1; _c = _a0
            for _q in _ps:   # 번역 자막도 한 줄씩 차례로(두 줄 동시 금지)
                _d = (_b0 - _a0) * len(_q) / _tl; natsubs.append((_c, _c + _d, _q)); _c += _d
        continue
    txt = s["narration"].strip()
    sents = [p.strip() for p in re.split(r"(?<=[.!?])\s+", txt) if p.strip()]
    # 자막 = 한 줄씩 차례로(두 줄 동시 표시 금지 — 사용자 지시 2026-11-15 오후)
    pieces = [c for se in sents for c in chunks(se)]
    tot = sum(len(p) for p in pieces) or 1
    acc = starts[i]
    for p in pieces:
        dd = durs[i] * len(p) / tot
        words = p.split()
        wt = sum(len(w) for w in words) or 1
        cs, used, k = int(round(dd * 100)), 0, []
        for wi, w in enumerate(words):
            wd = max(1, cs - used) if wi == len(words) - 1 else max(1, int(round(cs * len(w) / wt)))
            used += wd
            k.append(r"{\kf%d}%s" % (wd, w.replace("{", "(").replace("}", ")")))
        ev.append((acc, acc + dd, " ".join(k)))
        acc += dd
with open(WORK / "subs.ass", "w", encoding="utf-8") as f:
    f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n" % (W, H))
    f.write("[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n")
    # 사용자 승인 자막 스타일(2026-10-25, 고정 — 바꾸지 말 것): Pretendard Bold 58, 흰 알약 박스(BorderStyle 4, 여백 6),
    # 읽기 전 글자 남색(&H004D1F0B = #0B1F4D), 읽는 순간 왼쪽부터 파랑(&H00FF5C1A = #1A5CFF)으로 채워짐(\kf), 아래 가운데 MarginV 90
    f.write("Style: Sub,Pretendard,58,&H00FF5C1A,&H004D1F0B,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,4,6,0,2,70,70,90,1\n")
    # 원본 소리 구간 라벨: 왼쪽 위 흰 알약 + 남색 글자(자막과 같은 톤)
    # 원본 말소리 번역 자막: 같은 흰 알약·남색 글자(카라오케 없이 한 번에)
    f.write("Style: NatSub,Pretendard,54,&H004D1F0B,&H004D1F0B,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,4,6,0,2,200,200,90,1\n")
    f.write("Style: Badge,Pretendard,38,&H004D1F0B,&H004D1F0B,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,4,10,0,7,60,60,50,1\n")
    f.write("Style: Tag,Pretendard,40,&H004D1F0B,&H004D1F0B,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,4,8,0,7,70,70,60,1\n\n")
    f.write("[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    for a, b, x in ev:
        f.write("Dialogue: 0,%s,%s,Sub,,0,0,0,,%s\n" % (t(a), t(b), x))
    for a, b, x in natsubs:
        f.write("Dialogue: 0,%s,%s,NatSub,,0,0,0,,%s\n" % (t(a), t(b), x))
    for a, b, x in badges:
        f.write("Dialogue: 2,%s,%s,Badge,,0,0,0,,{\\fad(150,150)}%s\n" % (t(a), t(b), x))
    for a, b, x in labels:
        f.write("Dialogue: 1,%s,%s,Tag,,0,0,0,,{\\fad(200,200)}%s\n" % (t(a), t(b), x))
print("자막 OK (%d줄, 원본 소리 라벨 %d개 · 번역 자막 %d줄)" % (len(ev), len(labels), len(natsubs)))

# 4) 최종 렌더
fontdir = FONTDIR.replace("\\", "/").replace(":", "\\:")
assf = (WORK / "subs.ass").as_posix().replace(":", "\\:")
cmd = [FF, "-v", "error", "-stats", "-y", "-f", "concat", "-safe", "0", "-i", str(fl), "-i", str(WORK / "_audio_m.wav"),
       "-vf", "subtitles='%s':fontsdir='%s',format=yuv420p" % (assf, fontdir),
       "-r", "30", *venc.args("high"), "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
       "-shortest", "-movflags", "+faststart", str(OUT / "final.mp4")]
print(" ".join(cmd[:6]), "...")
subprocess.run(cmd, check=True)
print("완료:", OUT / "final.mp4")
