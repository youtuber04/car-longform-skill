# -*- coding: utf-8 -*-
"""순위 막대그래프(화이트·블루) — 판매량 영상용. 10줄까지.
배경 = 관련 차 실사(크게 흐리게 + 흰 베일, 천천히 흐름) / 위 = PIL 로 그린 그래프 프레임(rgba)을 ffmpeg 로 합성.
줄은 제자리에서 페이드 + 14px 위로(어지러운 등장 금지), 막대는 왼쪽에서 길이로 자라고 숫자는 0부터 올라간다.
python charts.py "OUT" <차트이름> <길이초> <배경영상> <배경시작초> <출력.mp4>
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
FONTS = Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard"
FX, FB, FM = [str(FONTS / n) for n in ("Pretendard-Black.otf", "Pretendard-Bold.otf", "Pretendard-SemiBold.otf")]
NAVY, BLUE, LIGHT, GRAY = (11, 31, 77), (26, 92, 255), (120, 160, 255), (110, 122, 150)
W, H, FPS = 1920, 1080, 30


def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def render(spec, dur, bg, bg_start, dst, note=""):
    rows = spec["rows"]; n = len(rows); unit = spec.get("unit", "")
    top, bottom = 250, 900
    rh = min(84, (bottom - top) / n); bar_h = int(rh * 0.56)
    fsz = int(min(40, rh * 0.48))
    fl, fv, fr = ImageFont.truetype(FB, fsz), ImageFont.truetype(FX, fsz), ImageFont.truetype(FX, int(fsz * 0.9))
    ft, fn = ImageFont.truetype(FX, 62), ImageFont.truetype(FM, 26)
    vmax = max(v for _, v in rows)
    _dec = any(abs(v - round(v)) > 1e-9 for _, v in rows)   # 소수 값이 있으면 소수 한 자리로(반올림 오표기 방지)
    _isdec = lambda f: abs(f - round(f)) > 1e-9
    _fmt_val = lambda v, final=None: ("{:,.1f}{}".format(v, unit) if _isdec(v if final is None else final) else "{:,}{}".format(int(round(v)), unit))
    x_rank, x_label, x_bar, bar_max = 130, 210, 700, 960
    # 숫자·이름이 흰 카드(90 ~ W-90) 밖으로 절대 나가지 않게 실제 글자 폭으로 자리를 잡는다(사용자 지시 2026-11-15, 현대 10조 '497,223대')
    _m = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    _tg = spec.get("tags") or [None] * n
    _ft = ImageFont.truetype(FX, int(fsz * 0.6))
    lab_w = max(_m.textlength(l, font=fl) + ((_m.textlength(tg, font=_ft) + 40) if tg else 0) for (l, _), tg in zip(rows, _tg))
    val_w = max(_m.textlength(_fmt_val(v), font=fv) for _, v in rows)
    x_bar = max(x_bar, int(x_label + lab_w + 36))
    bar_max = min(bar_max, int((W - 90 - 40) - (x_bar + 22) - val_w))
    while bar_max < 320 and fsz > 22:   # 그래도 좁으면 글자를 줄여 다시 잰다
        fsz -= 2
        fl, fv, fr = ImageFont.truetype(FB, fsz), ImageFont.truetype(FX, fsz), ImageFont.truetype(FX, int(fsz * 0.9))
        _ft = ImageFont.truetype(FX, int(fsz * 0.6))
        lab_w = max(_m.textlength(l, font=fl) + ((_m.textlength(tg, font=_ft) + 40) if tg else 0) for (l, _), tg in zip(rows, _tg))
        val_w = max(_m.textlength(_fmt_val(v), font=fv) for _, v in rows)
        x_bar = max(700, int(x_label + lab_w + 36))
        bar_max = min(960, int((W - 90 - 40) - (x_bar + 22) - val_w))
    assert x_bar + 22 + bar_max + val_w <= W - 90 - 30, "그래프 숫자가 카드 밖으로 나감"
    # 줄마다 등장 시각: 0.5초부터 0.28초 간격(총 등장 시간이 길면 간격 줄임)
    gap = min(0.28, max(0.12, (dur * 0.45) / max(n, 1)))
    t0 = [0.5 + i * gap for i in range(n)]
    static = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(static)
    d.rounded_rectangle([90, 70, W - 90, 930], 36, fill=(255, 255, 255, 150))
    d.rounded_rectangle([130, 112, 140, 176], 5, fill=BLUE + (255,))
    d.text((165, 104), spec["title"], font=ft, fill=NAVY)
    if note:
        d.text((W - 130 - d.textlength(note, font=fn), 128), note, font=fn, fill=GRAY)
    d.line([x_bar, top - 18, x_bar, top + n * rh - 10], fill=(210, 220, 240, 255), width=3)
    if isinstance(bg, list):   # 몽타주: 계속 움직이는 조각들을 이어 붙여 배경으로
        mont = str(Path(dst).with_suffix(".bg.mp4"))
        ins, flt = [], ""
        for k, (sp, ss, ln) in enumerate(bg):
            ins += ["-ss", str(ss), "-t", str(ln), "-i", sp]
            flt += "[%d:v]fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,setpts=PTS-STARTPTS[v%d];" % (k, k)
        flt += "".join("[v%d]" % k for k in range(len(bg))) + "concat=n=%d:v=1:a=0[o]" % len(bg)
        subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", flt, "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", mont], check=True)
        bg, bg_start = mont, 0
    p = subprocess.Popen([FF, "-v", "error", "-y", "-ss", str(bg_start), "-t", str(dur + 0.2), "-i", str(bg),
                          "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-filter_complex",
                          "[0:v]fps=30,scale=2880:-2,crop=1920:1080:x='(iw-ow)*t/%g':y='(ih-oh)*(0.5+0.4*sin(t/2.3))',boxblur=3:1,"
                          "drawbox=x=0:y=0:w=1920:h=1080:color=0xF2F6FF@0.25:t=fill[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]" % max(dur, 1),
                          "-map", "[v]", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(dst)],
                         stdin=subprocess.PIPE)
    nf = int(round(dur * FPS))
    # 카드 안을 천천히 떠다니는 옅은 파란 빛(정지 판정 방지 — 줄·글자 아래에 깔림)
    R = 420; yy, xx = np.mgrid[-R:R, -R:R]; g = np.clip(1 - np.sqrt(xx ** 2 + yy ** 2) / R, 0, 1) ** 1.6
    blob = np.zeros((2 * R, 2 * R, 4), np.uint8); blob[..., 0], blob[..., 1], blob[..., 2] = 110, 150, 255; blob[..., 3] = (g * 120).astype(np.uint8)
    blob = Image.fromarray(blob, "RGBA")
    for f in range(nf):
        t = f / FPS
        im = static.copy()
        for ph in (0.0, math.pi / 2):   # 두 빛을 90도 엇갈려 — 한쪽이 방향을 바꿀 때 다른 쪽은 가장 빠름
            bx = int(960 + 600 * math.sin(t / 2.6 + ph)) - R; by = int(500 + 240 * math.cos(t / 2.0 + ph)) - R
            im.alpha_composite(blob, (max(0, bx), max(0, by)), (max(0, -bx), max(0, -by)))
        # 카드 전체를 지나가는 은은한 빛 띠(3.2초 주기, 기울기 없이 세로 띠) — 막대가 다 자란 뒤에도 화면이 멈춰 보이지 않게
        if t > 1.0:
            ph = ((t - 1.0) % 3.2) / 3.2; bx = 90 + (W - 180 + 600) * ph - 300
            band = np.zeros((1, 600), np.float32); band[0] = np.sin(np.linspace(0, np.pi, 600)) * 46
            x0 = int(max(90, bx)); x1 = int(min(W - 90, bx + 600))
            if x1 > x0:
                arr = np.zeros((860, x1 - x0, 4), np.uint8); arr[..., :3] = 255
                arr[..., 3] = band[0, x0 - int(bx):x1 - int(bx)].astype(np.uint8)[None, :]
                im.alpha_composite(Image.fromarray(arr, "RGBA"), (x0, 70))
        d = ImageDraw.Draw(im)
        for i, (lab, val) in enumerate(rows):
            a = ease((t - t0[i]) / 0.45)
            if a <= 0:
                continue
            y = top + i * rh + (1 - a) * 14; al = int(255 * a)
            cy = y + rh / 2
            col = BLUE if i == 0 else LIGHT
            d.ellipse([x_rank - 4 - (6 if len(str(spec.get("ranks", [0])[0])) > 1 else 0), cy - 22, x_rank + 40 + (6 if len(str(spec.get("ranks", [0])[0])) > 1 else 0), cy + 22], fill=(col if i == 0 else (225, 233, 252)) + (al,))
            rs = str(spec.get("ranks", list(range(1, n + 1)))[i]); d.text((x_rank + 18 - d.textlength(rs, font=fr) / 2, cy - fsz * 0.55), rs, font=fr,
                                   fill=((255, 255, 255) if i == 0 else NAVY) + (al,))
            d.text((x_label, cy - fsz * 0.62), lab, font=fl, fill=NAVY + (al,))
            g = ease((t - t0[i] - 0.15) / 0.9)
            L = max(6, bar_max * (val / vmax) * g)
            d.rounded_rectangle([x_bar + 6, cy - bar_h / 2, x_bar + 6 + L, cy + bar_h / 2], bar_h // 2, fill=col + (al,))
            # 막대 위를 지나가는 은은한 빛(정지 판정 방지 — 줄마다 위상 다르게, 2.6초 주기)
            if g >= 1:
                ph = ((t + i * 0.37) % 2.6) / 2.6; sx = x_bar + 6 + (L + 160) * ph - 80
                x0s, x1s = max(x_bar + 6, sx - 110), min(x_bar + 6 + L, sx + 110)
                if x1s > x0s:
                    hi = tuple(int(c + (255 - c) * 0.38) for c in col)
                    d.rounded_rectangle([x0s, cy - bar_h / 2 + 4, x1s, cy + bar_h / 2 - 4], (bar_h - 8) // 2, fill=hi + (al,))
            vs = _fmt_val(val * g, val)
            d.text((x_bar + 22 + L, cy - fsz * 0.62), vs, font=fv, fill=NAVY + (al,))
        p.stdin.write(np.asarray(im, dtype=np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return dst


if __name__ == "__main__":
    out = Path(sys.argv[1]); name = sys.argv[2]
    spec = json.loads((out / "scenes_script.json").read_text(encoding="utf-8"))["charts"][name]
    render(spec, float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), sys.argv[6], spec.get("note", ""))
