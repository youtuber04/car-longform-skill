#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""본편용 이미지 생성 — kie.ai `gpt-image-2-5-flare-text-to-image` (팡피디 V2.1, V2.3 에서 2D 일러스트 추가).

소스 영상/공식 홈페이지 캡처/구글 이미지로도 장면을 채우지 못할 때, 또는 추상·개념 문장
(플랫폼 구조·배터리 셀·시장 비교·연표 등 실사가 없는 설명)에 **깔끔한 2D 일러스트가 더 맞을 때** 쓴다.
(원칙: 실사 소스 우선. 반복 금지 때문에 장면이 모자라면 먼저 더 받고/캡처/구글링, 그래도 없으면 생성.)
생성 이미지는 OUT/stills/<name>.png 로 저장 → still_motion.py 로 느린 켄번스 mp4(footage)로 만들어 씬에 꽂는다.

**--style 로 두 가지**(사용자 지시 2026-10-26):
  - `photo`(기본): 실사 다큐 톤(실제 차·공장·도로처럼).
  - `illust`: 모던 2D 플랫 일러스트(개념·구조·비교·연표 설명에 — 소스가 부족하거나 실사가 안 어울릴 때).

어느 쪽이든 화면에 글자·로고·워터마크를 넣지 않는다(한글 깨짐·상표 문제). 실존 인물은 그리지 않는다
(photo 는 가상 인물·멀리·뒷모습·실루엣 / illust 는 단순한 무표정·일반화된 형태). 16:9 기본.

CLI:
  python gen_image.py <OUT_dir> --name battery_plant --prompt "<장면 묘사, 영어>" [--style photo|illust] [--ratio 16:9] [--res 2K]
  → OUT/stills/battery_plant.png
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
_NO_TEXT = (" No text, no letters, no captions, no numbers, no logos, no watermarks, no UI anywhere in the image.")
GUARDS = {
    "photo": (" Photorealistic documentary still, natural realistic lighting, true-to-life detail, 16:9 news footage look."
              + _NO_TEXT +
              " Do not depict any real, identifiable public figure; any people are fictional and shown distant,"
              " from behind, or in silhouette. Clean, uncluttered composition suitable to sit under narration."),
    # 모던 2D 플랫 일러스트 — 개념·구조·비교·연표 설명용. 실사가 없거나 안 어울릴 때 소스로 쓴다.
    "illust": (" Clean modern 2D flat vector illustration, editorial infographic style, bold simple shapes,"
               " smooth flat colors with soft gradients, a limited harmonious palette, gentle soft shadows, crisp edges, 16:9."
               + _NO_TEXT +
               " Do not depict any real, identifiable public figure; any people are simple stylized faceless figures."
               " Flat background, generous negative space, clean uncluttered composition suitable to sit under narration."),
}
GUARD = GUARDS["photo"]  # 하위호환


def run(out_dir: Path, name: str, prompt: str, ratio: str = "16:9", res: str = "2K", style: str = "photo") -> Path:
    dst = out_dir / "stills" / ("%s.png" % name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_file() and dst.stat().st_size > 0:
        print("있음(재사용):", dst)
        return dst
    guard = GUARDS.get(style, GUARDS["photo"])
    K.generate(MODEL, {"prompt": prompt.strip() + guard, "aspect_ratio": ratio, "resolution": res},
               str(dst), verbose=False)
    print("이미지 생성(%s):" % style, dst)
    return dst


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--name", required=True, help="stills/<name>.png")
    ap.add_argument("--prompt", required=True, help="장면 묘사(영어). 글자·로고·실존인물 금지는 자동 부가.")
    ap.add_argument("--style", default="photo", choices=["photo", "illust"],
                    help="photo=실사 다큐 톤(기본), illust=모던 2D 플랫 일러스트(개념·구조·비교·연표)")
    ap.add_argument("--ratio", default="16:9")
    ap.add_argument("--res", default="2K")
    a = ap.parse_args()
    run(Path(a.out_dir), a.name, a.prompt, a.ratio, a.res, a.style)


if __name__ == "__main__":
    _main()
