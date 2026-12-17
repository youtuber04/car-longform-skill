#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kie.ai 고수준 생성 엔진.

- generate_image: z-image 로 배경/사용장면 이미지 (text-to-image, 9:16)
- image_to_video: Wan 2.6 Flash 로 상품사진 → 짧은 영상 (image-to-video)
- (tts: Gemini Flash TTS — 모델 확정 후 추가)

모델 이름은 .env(KIE_IMAGE_MODEL / KIE_VIDEO_MODEL)에서 바꿀 수 있어,
나중에 다른 모델로 교체해도 호출 코드는 그대로다.

CLI (테스트):
  python engine_kie.py image "밝은 스튜디오 배경" out.png --aspect 9:16
  python engine_kie.py i2v 상품.png out.mp4 --prompt "천천히 도는 제품"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kie_client as kc  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def _cfg():
    return kc.load_config()


def generate_image(prompt, out_path, aspect="9:16", model=None,
                   nsfw_checker=False, verbose=True):
    """z-image 텍스트→이미지. 반환: out_path."""
    model = model or _cfg().get("KIE_IMAGE_MODEL") or "z-image"
    inp = {"prompt": prompt, "aspect_ratio": aspect}
    if model == "z-image":
        inp["nsfw_checker"] = bool(nsfw_checker)  # z-image 전용 필드
    out, _urls = kc.generate(model, inp, out_path, verbose=verbose)
    return out


def clean_product(image_path, out_path, prompt=None, aspect="9:16", model=None,
                  verbose=True):
    """누끼+클린업: 실제 상품 이미지를 Nano Banana 이미지편집으로
    배경·박힌 글자 제거 후 깨끗한 스튜디오 제품컷으로. 제품 형태/색/로고는 유지.
    반환: out_path. (이 결과를 i2v 베이스로 사용)"""
    model = model or _cfg().get("KIE_IMAGE_MODEL") or "google/nano-banana"
    if not prompt:
        prompt = ("이미지 속 제품의 배경과 제품 위에 인쇄된 모든 글자·숫자·워터마크·배지를 "
                  "완전히 제거하고, 제품 하나만 깨끗하고 밝은 미니멀 스튜디오(부드러운 그림자, "
                  "흰색/연회색 배경)에 놓인 고급 제품 광고 사진으로 만들어줘. "
                  "제품의 형태·색상·비율·로고는 원본 그대로 정확히 유지. 사실적, "
                  "글자 없음, no text, no watermark.")
    url = kc.upload_file(image_path, verbose=verbose)
    last = None
    for key in ("image_urls", "image_url", "images"):
        inp = {"prompt": prompt, "aspect_ratio": aspect}
        inp[key] = [url] if key != "image_url" else url
        try:
            out, _urls = kc.generate(model, inp, out_path, verbose=verbose, max_retries=0)
            return out
        except kc.KieError as e:
            last = e
            if e.code in (422, 500) and ("required" in str(e) or "not support" in str(e)
                                         or "image" in str(e).lower()):
                continue
            raise
    raise last


def image_to_video(image_path, prompt, out_path, duration="5", resolution="720p",
                   audio=False, model=None, verbose=True):
    """Wan 2.6 Flash 이미지→영상. 로컬 이미지를 업로드 후 생성. 반환: out_path."""
    model = model or _cfg().get("KIE_VIDEO_MODEL") or "wan/2-6-flash-image-to-video"
    image_url = kc.upload_file(image_path, verbose=verbose)
    inp = {
        "image_urls": [image_url],
        "prompt": prompt,
        "duration": str(duration),
        "resolution": resolution,
        "audio": bool(audio),
    }
    out, _urls = kc.generate(model, inp, out_path, verbose=verbose, timeout=1800)
    return out


# kie.ai 의 ElevenLabs TTS(elevenlabs/text-to-speech-multilingual-v2 등)는 voice 에 '목소리 ID' 를 받는다.
# 내레이션에 어울리는 12종(남6/여6)을 이름으로 부를 수 있게 매핑(전체 67종 ID 도 그대로 넣을 수 있다).
# 미리듣기: https://static.aiquickdraw.com/elevenlabs/voice/<ID>.mp3   (docs.kie.ai/market/elevenlabs/...)
ELEVEN_MALE = [("Brian", "nPczCjzI2devNBz1zQrb", "깊고 울림 있는 편안한 톤"),
               ("Hank", "6F5Zhi321D3Oq7v1oNT4", "깊고 몰입감 있는 내레이터"),
               ("JohnnyKid", "8JVbfL6oEdmuxKn5DK2C", "진지하고 차분한 내레이터"),
               ("Benjamin", "LruHrtVF6PSyGItzMNHS", "깊고 따뜻한 차분함"),
               ("Jeff", "gs0tAILXbY5DNrJrsM6F", "품격 있고 힘 있는 울림"),
               ("Mark", "UgBBYS2sOqTuMpoF3BR0", "자연스러운 대화체")]
ELEVEN_FEMALE = [("Bella", "hpp4J3VqNfWAUOO0d1Us", "전문적이고 밝고 따뜻함"),
                 ("Cassidy", "56AoDkrOh6qfVPDXZ7Pt", "또렷하고 직설적"),
                 ("Tiffany", "6aDn1KB0hjpdcocrUkmq", "자연스럽고 친근함"),
                 ("Adeline", "5l5f8iK3YPeGga21rQIX", "부드러운 대화체"),
                 ("Lucy", "lcMyyd2HUfFzxdCaC4Ta", "산뜻하고 캐주얼"),
                 ("Allison", "1wGbFxmAM3Fgw63G1zZJ", "차분하고 편안함")]
ELEVEN_VOICES = {n.lower(): i for n, i, _ in ELEVEN_MALE + ELEVEN_FEMALE}


def is_eleven(model) -> bool:
    return str(model or "").startswith("elevenlabs/")


def eleven_voice_id(voice, default="Brian"):
    """이름(Brian) 또는 20자 ID 를 받아 ID 로. Gemini 보이스명(Charon 등)이 오면 기본값으로."""
    v = str(voice or "").strip()
    if v.lower() in ELEVEN_VOICES:
        return ELEVEN_VOICES[v.lower()]
    if len(v) == 20 and v.isalnum():
        return v
    if v:
        print("[tts] '%s' 는 ElevenLabs 목소리가 아님 → 기본 %s 사용" % (v, default))
    return ELEVEN_VOICES.get(str(default).lower(), default)


def _to_wav(src: str, dst: str):
    """ElevenLabs 결과(mp3)를 파이프라인 기준인 wav 로(44.1kHz 모노)."""
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import toolpaths  # scripts/toolpaths.py
    subprocess.run([toolpaths.ffmpeg() or "ffmpeg", "-y", "-loglevel", "error", "-i", src,
                    "-ar", "44100", "-ac", "1", dst], check=True)


def tts(text, out_path, voice=None, model=None, verbose=True, prev_text="", next_text=""):
    """TTS. 반환: out_path (wav).

    - Gemini(google/*-tts): speakers[{speaker_id, voice}] + dialogue_turns[{speaker_id, text}]
    - ElevenLabs(elevenlabs/*): text + voice(ID) + stability/similarity_boost/style/speed,
      previous_text/next_text 로 앞뒤 문장을 알려 씬별로 끊어 만들어도 억양이 이어지게 한다.
      language_code 는 multilingual v2 에선 넣으면 오류(문서) → 보내지 않는다.
    """
    cfg = _cfg()
    # 스킬 .env 의 TTS_ENGINE=elevenlabs → kie 를 거치지 않고 ElevenLabs 직접 API(eleven_client)
    if (cfg.get("TTS_ENGINE") or "").lower() == "elevenlabs":
        import eleven_client as EL
        return EL.tts(text, str(out_path), voice=voice, prev_text=prev_text, next_text=next_text)
    model = model or cfg.get("KIE_TTS_MODEL") or "google/gemini-3-8-flash-lite-tts"
    if is_eleven(model):
        f = lambda k, d: float(cfg.get(k) or d)
        inp = {"text": text,
               "voice": eleven_voice_id(voice or cfg.get("KIE_TTS_VOICE"), cfg.get("KIE_TTS_VOICE") or "Brian"),
               "stability": f("KIE_TTS_STABILITY", 0.5),
               "similarity_boost": f("KIE_TTS_SIMILARITY", 0.75),
               "style": f("KIE_TTS_STYLE", 0.0),
               "speed": max(0.7, min(1.2, f("KIE_TTS_SPEED", 1.0))),
               "timestamps": False,
               "previous_text": (prev_text or "")[-1500:],
               "next_text": (next_text or "")[:1500]}
        raw = str(Path(out_path).with_suffix(".eleven.mp3"))
        kc.generate(model, inp, raw, verbose=verbose)
        if str(out_path).lower().endswith(".wav"):
            _to_wav(raw, str(out_path))
            Path(raw).unlink(missing_ok=True)
        else:
            Path(raw).replace(out_path)
        return out_path
    voice = voice or cfg.get("KIE_TTS_VOICE") or "Charon"
    # kie 문서(docs.kie.ai/market/google/gemini-3-8-flash-lite-tts): 목소리 필드는 'voice_name'.
    # 'voice' 로 보내면 무시되고 기본값 Fola(여자)로 나온다(2026-10-25 확인 — 그 전 영상은 전부 Fola).
    turn = {"speaker_id": "Speaker 1", "text": text}
    style = cfg.get("KIE_TTS_STYLE_PROMPT")
    if style:
        turn["style"] = style
    # 2026-10-25: Gemini TTS 는 생성할 때마다 무작위로 12kHz 근처 '지직' 잡음이 섞인다(186줄 중 134줄 깨짐,
    # 사용자 "목소리가 깨져서 들린다"). temperature 를 낮추고, 만든 뒤 잡음(crackle)을 재서 기준을 넘으면
    # 다시 만든다. 끝까지 기준을 못 넘으면 가장 깨끗한 판에 9.5kHz 저역통과로 잔여 잡음만 걷어낸다.
    temp = float(cfg.get("KIE_TTS_TEMPERATURE") or 0.3)
    max_try = int(cfg.get("KIE_TTS_QC_TRIES") or 8)
    # 2026-11-05: 3.0 은 귀에 들리는 깨짐을 통과시켰다(IIHS 현대·기아 영상 사용자 지적) → 0.5. 저역통과는 아주 심할 때만(먹먹해짐).
    limit = float(cfg.get("KIE_TTS_CRACKLE_MAX") or 0.5)
    lp_over = float(cfg.get("KIE_TTS_LOWPASS_OVER") or 3.0)
    inp = {
        "speakers": [{"speaker_id": "Speaker 1", "voice_name": voice}],
        "dialogue_turns": [turn],
        "temperature": temp,
    }
    out_path = str(out_path)
    best, best_score = None, None
    for k in range(max_try):
        tmp = out_path + ".try%d.wav" % k
        kc.generate(model, inp, tmp, verbose=verbose)
        score = crackle_rate(tmp)
        if best_score is None or score < best_score:
            if best:
                Path(best).unlink(missing_ok=True)
            best, best_score = tmp, score
        else:
            Path(tmp).unlink(missing_ok=True)
        if score <= limit:
            break
    if best_score > lp_over:
        _lowpass(best, out_path)
        Path(best).unlink(missing_ok=True)
    else:
        Path(best).replace(out_path)
    if verbose:
        print("[tts-qc] %s 잡음 %.1f/초 (%d회 시도)%s" % (Path(out_path).name, best_score, k + 1,
              " → 저역통과" if best_score > lp_over else ""))
    return out_path


def crackle_rate(path) -> float:
    """TTS 음질 검사 — 이웃 샘플이 0.35 넘게 튀는 횟수/초. 사용자가 고른 정상 Charon 샘플은 0.0,
    깨져 들리는 줄은 20~400. 3 이하면 통과."""
    import wave
    import numpy as np
    w = wave.open(str(path), "rb")
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    sec = len(x) / float(w.getframerate() or 24000)
    w.close()
    if len(x) < 2:
        return 999.0
    return float((np.abs(np.diff(x)) > 0.35).sum() / max(sec, 0.1))


def _lowpass(src, dst):
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import toolpaths
    subprocess.run([toolpaths.ffmpeg() or "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                    "-af", "lowpass=f=9500:poles=2,lowpass=f=9500:poles=2", "-ar", "24000", "-ac", "1", str(dst)],
                   check=True)


def _main():
    ap = argparse.ArgumentParser(description="Kie.ai 생성 엔진 테스트")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("image")
    pi.add_argument("prompt")
    pi.add_argument("out")
    pi.add_argument("--aspect", default="9:16")

    pv = sub.add_parser("i2v")
    pv.add_argument("image")
    pv.add_argument("out")
    pv.add_argument("--prompt", default="제품을 부드럽게 보여주는 느린 카메라 움직임")
    pv.add_argument("--duration", default="5")
    pv.add_argument("--resolution", default="720p")
    pv.add_argument("--audio", action="store_true")

    pt = sub.add_parser("tts")
    pt.add_argument("text")
    pt.add_argument("out")
    pt.add_argument("--voice", default=None)

    pc = sub.add_parser("clean")   # 누끼+클린업
    pc.add_argument("image")
    pc.add_argument("out")
    pc.add_argument("--aspect", default="9:16")
    pc.add_argument("--prompt", default=None)

    args = ap.parse_args()
    if args.cmd == "image":
        out = generate_image(args.prompt, args.out, aspect=args.aspect)
    elif args.cmd == "tts":
        out = tts(args.text, args.out, voice=args.voice)
    elif args.cmd == "clean":
        out = clean_product(args.image, args.out, prompt=args.prompt, aspect=args.aspect)
    else:
        out = image_to_video(args.image, args.prompt, args.out,
                             duration=args.duration, resolution=args.resolution,
                             audio=args.audio)
    print("[done] %s" % out)


if __name__ == "__main__":
    _main()
