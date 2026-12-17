# -*- coding: utf-8 -*-
"""오른쪽 위 출처 표시 '출처: [빨간 유튜브 로고] @핸들' 을 완성본 전체에 입힌다(사용자 지시 2026-11-08).
- 평소: 왼쪽 위 띠(y 34~96)와 가운데 높이(65)를 맞춤 / 챕터 카드(type3d — 그 자리에 'PART 0N / 05')에서만 맨 위(y 8~42)
- 'YouTube' 글자 대신 로고. 핸들은 실제 채널 주소와 같게(yt-dlp --print "%(uploader_url)s" 로 확인)
python credit.py "OUT" --fresh [--handle @DirtyTesla]   (assemble 직후 --fresh. 기본 핸들: pip_config.json 의 credit_handle)
입력 OUT/final_nocredit.mp4 (없으면 final.mp4 를 복사) → 출력 OUT/final.mp4 (소리는 재인코딩 없이 그대로)
"""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FF = str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
F = str(Path(__file__).resolve().parents[2] / "assets" / "fonts_pretendard" / "Pretendard-SemiBold.otf")


def pill(path, handle, y0, y1, fs):
    S = 4; im = Image.new("RGBA", (1920 * S, 1080 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F, fs * S); t1 = "출처:"
    w1, w2 = d.textlength(t1, font=f), d.textlength(handle, font=f)
    lh = int(fs * 1.0) * S; lw = int(lh * 1.42); gap, pad = 9 * S, 20 * S
    x1 = 1866 * S; x0 = x1 - (pad + w1 + gap + lw + gap + w2 + pad); Y0, Y1 = y0 * S, y1 * S
    d.rounded_rectangle([x0, Y0, x1, Y1], (Y1 - Y0) // 2, fill=(11, 31, 77, 190))
    ty = (Y0 + Y1) / 2 - fs * S * 0.62; x = x0 + pad
    d.text((x, ty), t1, font=f, fill="white"); x += w1 + gap
    ly = (Y0 + Y1) / 2 - lh / 2
    d.rounded_rectangle([x, ly, x + lw, ly + lh], 6 * S, fill=(255, 0, 0, 255))
    cx, cy = x + lw / 2 + 1.5 * S, ly + lh / 2; r = lh * 0.27
    d.polygon([(cx - r, cy - r * 1.15), (cx - r, cy + r * 1.15), (cx + r * 1.1, cy)], fill="white")
    d.text((x + lw + gap, ty), handle, font=f, fill="white")
    im.resize((1920, 1080), Image.LANCZOS).save(path)


def main():
    OUT = Path(sys.argv[1]).resolve()
    handle = sys.argv[sys.argv.index("--handle") + 1] if "--handle" in sys.argv else \
        json.loads((OUT / "pip_config.json").read_text(encoding="utf-8"))["credit_handle"]
    (OUT / "_pip").mkdir(exist_ok=True)
    src = OUT / "final_nocredit.mp4"
    if "--fresh" in sys.argv or not src.is_file():   # assemble 직후엔 반드시 --fresh (출처 없는 새 final.mp4 를 보관)
        shutil.copy2(OUT / "final.mp4", src)
    pill(OUT / "_pip/credit_mid.png", handle, 41, 89, 24)
    pill(OUT / "_pip/credit_top.png", handle, 8, 42, 22)
    d = json.loads((OUT / "scenes.json").read_text(encoding="utf-8")); t = 0.0; cards = []
    for s in d["scenes"]:
        w = wave.open(str(OUT / s["audio"])); du = w.getnframes() / w.getframerate(); w.close()
        if (s.get("media") or {}).get("kind") == "type3d":
            cards.append((t, t + du))
        t += du
    on = "+".join("between(t,%.3f,%.3f)" % c for c in cards) or "0"
    fc = ("[0:v][1:v]overlay=0:0:shortest=1:enable='not(%s)'[a];[a][2:v]overlay=0:0:shortest=1:enable='%s',format=yuv420p[v]" % (on, on))
    subprocess.run([FF, "-v", "error", "-y", "-i", str(src), "-loop", "1", "-i", str(OUT / "_pip/credit_mid.png"),
                    "-loop", "1", "-i", str(OUT / "_pip/credit_top.png"), "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-c:a", "copy", "-movflags", "+faststart", str(OUT / "final.mp4")], check=True)
    print("출처 표시 OK (%s, 챕터 카드 %d곳은 맨 위)" % (handle, len(cards)))


if __name__ == "__main__":
    main()
