# -*- coding: utf-8 -*-
"""V3.0 원본 작은 창(PiP) 합성 — 해외 실험·리뷰 원본 한 편을 작은 창으로 인용하고 우리 톤(화이트·블루)으로 해설.
(2026-11-08 테슬라 FSD 12가지 극한 실험 영상에서 확정, 사용자 승인)

화면: 배경 = 같은 원본을 크게 흐리게 + 흰 베일(천천히 흐름) / 창 = 64,112 1360x765 둥근 흰 테두리(그림자는 창 바깥만)
      왼쪽 위 띠 = "<tag_prefix> TEST 0N" + 항목 이름 (원본 소리 구간은 빨간 띠 "<tag_prefix> · 장면명")
      오른쪽 카드 = 큰 번호 / 총수 · 항목 이름 · 결과 칩(pass 파랑·mid 주황·fail 빨강) · 진행 점 · 작은 출처
창 안 원본: 검은·남색 테두리(광고 액자·REPLAY 화면) 자동 감지 → 잘라 16:9 확대(검은 화면 절대 금지)
            + 1.1배 등속 드리프트(작은 창·실내 시점의 '정지' 판정 방지)

사용:
  python pip.py "OUT" assign            → OUT/pip_map.json (scenes_tts.json 순서 + _nat_plan.json 원본 소리 구간)
  python pip.py "OUT" render [N] [ids]  → OUT/footage/pNNN.mp4 · nat_NN.mp4 (+ audio/nat_NN.wav, -18 LUFS)
설정: OUT/pip_config.json (예시: references/examples/pip_config_테슬라FSD.json)
"""
import json
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FONTS = Path(__file__).resolve().parents[2] / "assets" / "fonts_pretendard"
FX, FB, FM = [str(FONTS / n) for n in ("Pretendard-Black.otf", "Pretendard-Bold.otf", "Pretendard-SemiBold.otf")]
NAVY, BLUE, ORANGE, RED, GRAY = (11, 31, 77), (26, 92, 255), (242, 140, 24), (225, 45, 57), (120, 132, 160)
WX, WY, WW, WH = 64, 112, 1360, 765

OUT = SRC = None
C = {}
D = {}
TESTS = {}


def init(out):
    """OUT 폴더의 pip_config.json·scenes_tts.json 을 읽어 전역에 반영"""
    global OUT, SRC, C, D, TESTS
    OUT = Path(out).resolve()
    C = json.loads((OUT / "pip_config.json").read_text(encoding="utf-8"))
    SRC = OUT / C.get("source", "source/src.mp4")
    sp = OUT / "scenes_tts.json"
    D = json.loads((sp if sp.is_file() else OUT / "scenes.json").read_text(encoding="utf-8"))
    TESTS = {int(k): v for k, v in D["tests"].items()}
    (OUT / "_pip").mkdir(exist_ok=True); (OUT / "footage").mkdir(exist_ok=True)


def pools():
    return {int(k): [tuple(x) for x in v] for k, v in C.get("pools", {}).items()}


def sponsor_pre(a):
    sp = C.get("sponsor")
    if sp and sp[0] <= a < sp[1]:
        x, y, w, h = C.get("sponsor_crop", [0, 0, 1, 1])
        return "crop=iw*%g:ih*%g:iw*%g:ih*%g," % (w, h, x, y)
    return ""


def wav_dur(p):
    w = wave.open(str(OUT / p)); d = w.getnframes() / float(w.getframerate()); w.close(); return d


# ───────────────── 배정
def assign():
    nat = json.loads((OUT / "_nat_plan.json").read_text(encoding="utf-8"))
    used = [(n["a"] - 0.5, n["b"] + 0.5) for n in nat] + [tuple(x) for x in C.get("ban", [])]
    P = pools(); fb = tuple(C.get("fallback_pool", [0, 1e9])); mins = float(C.get("min_speed", 0.6))
    items, ni = [], 0
    for i, s in enumerate(D["scenes"]):
        while ni < len(nat) and nat[ni]["after"] == i:
            n = nat[ni]; items.append({"kind": "nat", "nat": ni + 1, "test": n["test"], "a": n["a"], "b": n["b"], "label": n["label"]}); ni += 1
        items.append({"kind": "scene", "id": s["id"], "test": s["test"], "res": s.get("res", False), "need": wav_dur(s["audio"]) + 0.5})
    while ni < len(nat):
        n = nat[ni]; items.append({"kind": "nat", "nat": ni + 1, "test": n["test"], "a": n["a"], "b": n["b"], "label": n["label"]}); ni += 1

    def free(a, b, need):
        cur = a
        for x0, x1 in sorted(used) + [(b, b)]:
            if x1 <= cur:
                continue
            if min(x0, b) - cur >= need:
                return cur
            cur = max(cur, x1)
            if cur >= b:
                break
        return None

    # 항목마다 원본 구간이 모자라면 같은 항목 장면을 느리게(최저 min_speed) 재생 — 다른 항목 화면으로 메우지 않는다
    def avail(t):
        tot = 0.0
        for a, b in P.get(t, []):
            xs = sorted((max(a, x0), min(b, x1)) for x0, x1 in used if x1 > a and x0 < b)
            cov, cur = 0.0, a
            for x0, x1 in xs:
                if x1 > cur:
                    cov += x1 - max(x0, cur); cur = x1
            tot += (b - a) - cov
        return tot
    speed = {}
    for t in P:
        need = sum(it["need"] for it in items if it["kind"] == "scene" and it["test"] == t)
        speed[t] = max(mins, min(1.0, avail(t) * 0.9 / need)) if need else 1.0
    print("재생 속도", {t: round(v, 2) for t, v in speed.items() if v < 1})
    miss = []
    for it in items:
        if it["kind"] != "scene":
            continue
        t = it["test"]; it["speed"] = round(speed.get(t, 1.0), 3); need = it["need"] * it["speed"]
        st = None
        for a, b in P.get(t, []) + [fb]:
            st = free(a, b, need)
            if st is not None:
                break
        if st is None:
            miss.append(it["id"]); continue
        it["a"], it["b"] = round(st, 2), round(st + need, 2); it["out"] = round(it["need"], 2)
        used.append((st, st + need))
    (OUT / "pip_map.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print("배정 %d · 원본 소리 %d · 부족 %s" % (sum(1 for x in items if x["kind"] == "scene"), len(nat), miss))


# ───────────────── 그래픽
def overlay(test, res, nat_label=None):
    total = int(C.get("item_total", 12)); word = C.get("item_word", "TEST"); pre = C.get("tag_prefix", "").strip()
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    # 창 그림자(창 바깥에만 — 창 위를 덮으면 원본 전체가 35% 어두워진다) + 흰 테두리
    sh = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([WX - 4, WY + 14, WX + WW + 4, WY + WH + 22], 34, fill=(20, 40, 100, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(20))
    hole = Image.new("L", (1920, 1080), 255); ImageDraw.Draw(hole).rounded_rectangle([WX, WY, WX + WW - 1, WY + WH - 1], 26, fill=0)
    sh.putalpha(Image.fromarray(np.minimum(np.array(sh.getchannel("A")), np.array(hole))))
    im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im)
    d.rounded_rectangle([WX - 10, WY - 10, WX + WW + 10, WY + WH + 10], 34, outline=(255, 255, 255, 255), width=10)
    name, result = TESTS[test]
    # 왼쪽 위 띠
    if nat_label:   # 원본 소리 구간: '원본 소리' 단어는 넣지 않는다(사용자 지시 2026-11-08)
        txt = ((pre + " · ") if pre else "") + nat_label.replace("원본 소리 · ", ""); f = ImageFont.truetype(FB, 34)
        w = int(d.textlength(txt, font=f)) + 96
        d.rounded_rectangle([WX - 10, 34, WX - 10 + w, 96], 31, fill=(225, 45, 57, 245))
        d.ellipse([WX + 16, 56, WX + 34, 74], fill=(255, 255, 255))
        d.text((WX + 48, 44), txt, font=f, fill=(255, 255, 255))
    else:
        tag = ("%s %s %02d" % (pre, word, test)).strip() if 1 <= test <= total else ("%s %s" % (pre, C.get("intro_tag", ""))).strip()
        f1 = ImageFont.truetype(FX, 34); f2 = ImageFont.truetype(FB, 34)
        w1 = int(d.textlength(tag, font=f1)); w2 = int(d.textlength(name, font=f2))
        d.rounded_rectangle([WX - 10, 34, WX + w1 + w2 + 90, 96], 31, fill=(255, 255, 255, 250))
        d.rounded_rectangle([WX - 10, 34, WX + w1 + 40, 96], 31, fill=BLUE + (255,))
        d.text((WX + 15, 43), tag, font=f1, fill=(255, 255, 255))
        d.text((WX + w1 + 60, 43), name, font=f2, fill=NAVY)
    # 오른쪽 카드
    cx0, cy0, cx1, cy1 = WX + WW + 34, WY - 10, 1866, WY + WH + 10
    d.rounded_rectangle([cx0, cy0, cx1, cy1], 30, fill=(255, 255, 255, 246))
    if 1 <= test <= total:
        d.text((cx0 + 34, cy0 + 26), word, font=ImageFont.truetype(FB, 30), fill=GRAY)
        d.text((cx0 + 28, cy0 + 56), "%02d" % test, font=ImageFont.truetype(FX, 150), fill=BLUE)
        d.text((cx0 + 236, cy0 + 150), "/ %d" % total, font=ImageFont.truetype(FB, 34), fill=GRAY)
        fn = ImageFont.truetype(FX, 40); y = cy0 + 250
        words, line, lines = name.split(" "), "", []
        for w_ in words:
            t_ = (line + " " + w_).strip()
            if d.textlength(t_, font=fn) <= 310: line = t_
            else: lines.append(line); line = w_
        lines.append(line)
        for ln in lines[:3]:
            d.text((cx0 + 34, y), ln, font=fn, fill=NAVY); y += 54
        y += 18; d.line([cx0 + 34, y, cx1 - 34, y], fill=(220, 228, 245), width=3); y += 26
        d.text((cx0 + 34, y), "결과", font=ImageFont.truetype(FB, 28), fill=GRAY); y += 46
        if res and result:
            col = {"pass": BLUE, "mid": ORANGE, "fail": RED}[C.get("result_kind", {}).get(str(test), "pass")]
            fr = ImageFont.truetype(FB, 28)
            for part in result.split(" · "):
                w = int(d.textlength(part, font=fr)) + 40
                d.rounded_rectangle([cx0 + 34, y, cx0 + 34 + w, y + 48], 24, fill=col + (255,))
                d.text((cx0 + 54, y + 7), part, font=fr, fill=(255, 255, 255)); y += 60
        else:
            d.rounded_rectangle([cx0 + 34, y, cx0 + 180, y + 48], 24, outline=(200, 210, 232), width=3)
            d.text((cx0 + 58, y + 7), "진행 중", font=ImageFont.truetype(FB, 28), fill=GRAY)
        # 진행 점(6칸씩 줄)
        rows_ = (total + 5) // 6; py = cy1 - 110 - rows_ * 40
        for k in range(total):
            x = cx0 + 34 + (k % 6) * 52; yy = py + (k // 6) * 40
            on = (k + 1) == test; done = (k + 1) < test
            d.rounded_rectangle([x, yy, x + 40, yy + 26], 13, fill=(BLUE if on else (150, 180, 255) if done else (225, 232, 248)) + (255,))
    else:
        title = C.get("card_titles", {}).get(str(test), name)
        d.multiline_text((cx0 + 34, cy0 + 40), title, font=ImageFont.truetype(FX, 54), fill=NAVY, spacing=14)
        d.rounded_rectangle([cx0 + 34, cy0 + 300, cx0 + 110, cy0 + 308], 4, fill=BLUE + (255,))
    if C.get("card_credit"):
        d.text((cx0 + 34, cy1 - 54), C["card_credit"], font=ImageFont.truetype(FM, 22), fill=GRAY)
    return im


def detect_border(it, pre):
    """원본 속 검은·남색 테두리(광고 액자, REPLAY 화면, 레터박스) 감지 → 어느 순간에도 테두리가 안 보이는 16:9 영역(비율).
    행·열 평균 밝기 30 기준(테두리 12~24, 실내 어두운 화면도 37 이상). 테두리 없으면 None."""
    a, b = it["a"], it["b"]; n = max(3, int((b - a) * 2))
    r = subprocess.run([FF, "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", str(SRC), "-vf",
                        pre + "fps=%g,scale=320:180,format=gray" % (n / max(b - a, 0.5)), "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(r, np.uint8)[: (len(r) // 57600) * 57600].reshape(-1, 180, 320).astype(float)
    if not len(fr):
        return None
    T = 30.0; bs = []
    for f in fr:
        rows, cols = np.where(f.mean(1) > T)[0], np.where(f.mean(0) > T)[0]
        if len(rows) < 20 or len(cols) < 40:
            continue
        bs.append((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))
    if not bs:
        return None
    bs = np.array(bs); x0, y0 = bs[:, 0].max(), bs[:, 1].max(); x1, y1 = bs[:, 2].min(), bs[:, 3].min()
    if x1 - x0 < 160 or y1 - y0 < 90:
        x0, y0, x1, y1 = np.median(bs, 0)
    m = 2
    x0, y0, x1, y1 = x0 + m * (x0 > 0), y0 + m * (y0 > 0), x1 - m * (x1 < 320), y1 - m * (y1 < 180)
    w, h = x1 - x0, y1 - y0
    if w / h > 16 / 9:
        nw = h * 16 / 9; x0 += (w - nw) / 2; w = nw
    else:
        nh = w * 9 / 16; y0 += (h - nh) / 2; h = nh
    if w >= 316:
        return None
    return [round(float(x0) / 320, 4), round(float(y0) / 180, 4), round(float(w) / 320, 4), round(float(h) / 180, 4)]


def mask_png():
    p = OUT / "_pip" / ("mask_%dx%d.png" % (WW, WH))
    if not p.is_file():
        m = Image.new("L", (WW, WH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, WW - 1, WH - 1], 26, fill=255); m.save(p)
    return p


def render_item(it):
    if it["kind"] == "scene":
        name = "p%03d" % it["id"]; ov = overlay(it["test"], it["res"])
    else:
        name = "nat_%02d" % it["nat"]; ov = overlay(it["test"], True, it["label"])
    ovp = OUT / "_pip" / (name + ".png"); ov.save(ovp)
    dst = OUT / "footage" / (name + ".mp4")
    pre = sponsor_pre(it["a"])
    bc = detect_border(it, pre); it = dict(it, bcrop=bc, cfg=C.get("tag_prefix", ""))
    sig = OUT / "footage" / (name + ".json"); spec = json.dumps(it, sort_keys=True, ensure_ascii=False)
    if dst.is_file() and sig.is_file() and sig.read_text(encoding="utf-8") == spec:
        return name
    a, b = it["a"], it["b"]; sp = it.get("speed", 1.0); dur = it.get("out", b - a)
    crop = pre
    if bc:
        crop += "crop=iw*%g:ih*%g:iw*%g:ih*%g," % (bc[2], bc[3], bc[0], bc[1])
    k = (it.get("id") or it.get("nat") or 0) % 4
    T = max(dur, 0.5)
    fx = ["(iw-ow)*t/%g" % T, "(iw-ow)*(1-t/%g)" % T, "(iw-ow)*t/%g" % T, "(iw-ow)*(1-t/%g)" % T][k]
    fy = ["(ih-oh)*(0.2+0.6*t/%g)" % T, "(ih-oh)*(0.8-0.6*t/%g)" % T, "(ih-oh)*(0.8-0.6*t/%g)" % T, "(ih-oh)*(0.2+0.6*t/%g)" % T][k]
    zw, zh = int(WW * 1.1) // 2 * 2, int(WH * 1.1) // 2 * 2
    fg = ("[0:v]%ssetpts=PTS/" + str(sp) + ",fps=30,split[s1][s2];"
          "[s1]scale=2400:-2,crop=1920:1080:x='(iw-ow)*t/" + str(T) + "':y=(ih-oh)/2,boxblur=24:2,drawbox=x=0:y=0:w=1920:h=1080:color=0xEEF3FF@0.72:t=fill[bg];"
          "[s2]scale=" + str(zw) + ":" + str(zh) + ",crop=%d:%d:x='" + fx + "':y='" + fy + "',format=rgba[w];[1:v]format=gray[m];[w][m]alphamerge[wr];"
          "[bg][wr]overlay=%d:%d[b1];[b1][2:v]overlay=0:0,format=yuv420p[v]") % (crop, WW, WH, WX, WY)
    subprocess.run([FF, "-v", "error", "-y", "-ss", str(a), "-t", str(b - a + 0.1), "-i", str(SRC), "-loop", "1", "-i", str(mask_png()),
                    "-loop", "1", "-i", str(ovp), "-filter_complex", fg, "-map", "[v]", "-t", str(dur), "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", str(dst)], check=True)
    if it["kind"] == "nat":   # 원본 소리 → -18 LUFS 모노 24kHz(내레이션과 같은 형식)
        (OUT / "audio").mkdir(exist_ok=True)
        subprocess.run([FF, "-v", "error", "-y", "-ss", str(a), "-t", str(dur), "-i", str(SRC), "-vn", "-ac", "1", "-ar", "24000",
                        "-af", "loudnorm=I=-18:TP=-2:LRA=11", str(OUT / "audio" / (name + ".wav"))], check=True)
    sig.write_text(spec, encoding="utf-8")
    return name


def render(workers=4, only=None, skip_ids=()):
    items = json.loads((OUT / "pip_map.json").read_text(encoding="utf-8"))
    todo = [it for it in items if "a" in it and not (it["kind"] == "scene" and it["id"] in skip_ids)
            and (not only or str(it.get("id", "n%d" % it.get("nat", 0))) in only)]
    with ThreadPoolExecutor(workers) as ex:
        done = list(ex.map(render_item, todo))
    print("합성 %d개" % len(done))


if __name__ == "__main__":
    init(sys.argv[1])
    if sys.argv[2] == "assign":
        assign()
    else:
        only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
        render(int(sys.argv[3]) if len(sys.argv) > 3 else 4, only)
