#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""썸네일 배경 이미지를 kie.ai `gpt-image-2-5-flare-text-to-image` 로 만든다(사용자 지시 2026-10-24).

글자는 이미지 모델에 맡기지 않는다(한글이 깨지거나 틀릴 수 있음) — 배경만 만들고, 글자는 thumbnail.py --layout overlay 가 얹는다.
실존 인물(멤버 얼굴)을 AI 로 그리지 않는다: 무대 위 인물은 멀리·뒷모습·실루엣으로, 얼굴을 알아볼 수 없게. 로고·상표도 넣지 않는다.

CLI:
  python thumb_ai.py <OUT_dir> --name bg_1 --prompt "..." [--ratio 16:9] [--res 2K]
  → OUT/썸네일/_배경/bg_1.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "engines"))
import kie_client as K  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

MODEL = "gpt-image-2-5-flare-text-to-image"
GUARD = (" No text, no letters, no captions, no logos, no watermarks anywhere in the image."
         " Real public figures never appear; any people are fictional, distant, seen from behind or in silhouette."
         " Leave the top 30% of the frame visually calm (sky, ceiling or soft background) so large headline text can sit there."
         " Photorealistic, high contrast, vivid, cinematic YouTube thumbnail background.")


def run(out_dir: Path, name: str, prompt: str, ratio: str = "16:9", res: str = "2K") -> Path:
    dst = out_dir / "썸네일" / "_배경" / ("%s.png" % name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_file() and dst.stat().st_size > 0:
        print("있음(재사용):", dst)
        return dst
    K.generate(MODEL, {"prompt": prompt.strip() + GUARD, "aspect_ratio": ratio, "resolution": res}, str(dst), verbose=False)
    print("배경 생성:", dst)
    return dst


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--name", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--ratio", default="16:9")
    ap.add_argument("--res", default="2K")
    a = ap.parse_args()
    run(Path(a.out_dir), a.name, a.prompt, a.ratio, a.res)


if __name__ == "__main__":
    _main()
