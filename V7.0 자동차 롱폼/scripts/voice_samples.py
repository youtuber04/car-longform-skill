#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TTS 보이스 샘플 생성 — 남6/여6 총 12종(.env KIE_TTS_MODEL 이 ElevenLabs 면 ElevenLabs 12종, 아니면 Gemini).

같은 한국어 뉴스 문장을 12개 보이스로 합성 → 사용자가 듣고 고름 →
고른 보이스를 build 단계에서 --voice 로 전달(공용 .env는 건드리지 않음).

파일명은 `M1_Puck.wav`, `F1_Kore.wav` 처럼 성별/번호/보이스명으로 저장해
사용자가 목록에서 바로 구분할 수 있게 한다.

성별은 Gemini TTS 보이스의 일반적 음색 기준의 '추천 분류'이며 100% 고정은 아니다.
결국 귀로 듣고 고르는 게 목적이라, 분류가 애매하면 그냥 둘 다 들려주면 된다.

CLI:
  python voice_samples.py <outdir>
  python voice_samples.py <outdir> --voices Puck,Kore --text "..."
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "engines"))
import engine_kie as E  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# 뉴스 내레이션에 어울리는 12종(남6/여6). 순서가 곧 M1..M6 / F1..F6.
MALE = ["Charon", "Puck", "Fenrir", "Orus", "Enceladus", "Iapetus"]
FEMALE = ["Kore", "Aoede", "Leda", "Callirrhoe", "Despina", "Sulafat"]

# 샘플 문장은 뉴스 톤(사실 전달체)으로. 보이스의 '진행자 느낌'을 가늠하기 좋게.
DEFAULT_TEXT = ("안녕하세요. 지금부터 오늘의 주요 소식을 정리해 드리겠습니다. "
                "이 목소리로 뉴스 영상을 만들어 드릴게요.")


def _labeled():
    """[(label, voice), ...] 순서대로. label = M1_Charon 형태.
    .env 의 KIE_TTS_MODEL 이 ElevenLabs 면 ElevenLabs 내레이션 12종(M1_Brian ...)으로."""
    if (E._cfg().get("TTS_ENGINE") or "").lower() == "elevenlabs":   # ElevenLabs 직접: 한국어 원어민 목소리
        import eleven_client as EL
        male = [n for n, _, _ in EL.KO_MALE]
        female = [n for n, _, _ in EL.KO_FEMALE]
    elif E.is_eleven(E._cfg().get("KIE_TTS_MODEL")):
        male = [n for n, _, _ in E.ELEVEN_MALE]
        female = [n for n, _, _ in E.ELEVEN_FEMALE]
    else:
        male, female = MALE, FEMALE
    pairs = []
    for i, v in enumerate(male, 1):
        pairs.append(("M%d_%s" % (i, v), v))
    for i, v in enumerate(female, 1):
        pairs.append(("F%d_%s" % (i, v), v))
    return pairs


def make(outdir, voices=None, text=DEFAULT_TEXT):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    if voices:
        pairs = [(v, v) for v in voices]
    else:
        pairs = _labeled()
    results = []
    for label, v in pairs:
        path = out / ("%s.wav" % label)
        try:
            E.tts(text, str(path), voice=v, verbose=False)
            results.append((label, v, str(path)))
            print("ok   %-14s (%s)" % (label, v))
        except Exception as e:
            print("fail %-14s %s" % (label, str(e)[:150]))
    print("\n== 생성 완료: %d/%d ==" % (len(results), len(pairs)))
    print("남자: M1~M6, 여자: F1~F6. 고른 파일명의 보이스명을 build 의 voice 로 사용.")
    return results


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--voices", default=None,
                    help="쉼표구분 보이스명(지정 시 성별 라벨 없이 그 목록만)")
    ap.add_argument("--text", default=DEFAULT_TEXT)
    a = ap.parse_args()
    voices = [v.strip() for v in a.voices.split(",")] if a.voices else None
    make(a.outdir, voices, a.text)


if __name__ == "__main__":
    _main()
