# -*- coding: utf-8 -*-
"""ElevenLabs 직접 API — TTS · 효과음(sound-generation) · 배경음악(music).

키: 환경변수 ELEVENLABS_API_KEY > 스킬 폴더 .env.local > .env  (키를 출력하지 않는다)
설정(스킬 .env): TTS_ENGINE=elevenlabs, ELEVEN_TTS_MODEL=eleven_v4_turbo, ELEVEN_TTS_VOICE=<이름|ID>,
                ELEVEN_TTS_STABILITY / _SIMILARITY / _STYLE / _SPEED
결과 mp3 는 파이프라인 기준인 wav(44.1kHz 모노)로 바꿔 저장한다(효과음·음악은 mp3 그대로도 가능).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2]
API = "https://api.elevenlabs.io"

# 이 계정에서 쓸 수 있는 한국어 원어민 목소리(내레이션용). 이름 또는 ID 로 부른다.
KO_MALE = [("Minho", "U1cJYS4EdbaHmfR7YzHd", "중년 · 차분하고 또렷한 내레이션"),
           ("YohanKoo", "4JJwo477JUAx3HV0T7n7", "중년 · 자신감 있는 권위"),
           ("Gale", "K3qo7ugXmpT87FDhLBbN", "중년 · 친근하고 자연스러움"),
           ("HarryKim", "pb3lVZVjdFWbkhPKlelB", "중년 · 대화체"),
           ("June", "3MTvEr8xCMCC2mL9ujrI", "청년 · 서울 표준 내레이션"),
           ("Haechan", "prgs92xTdxeczorJi7ez", "청년 · 이야기체")]
KO_FEMALE = [("Hanna", "zgDzx5jLLCqEp6Fl7Kl7", "청년 · 자연스럽고 또렷함"),
             ("Sian", "5n5gqmaQi9Ewevrz7bOS", "청년 · 부드럽고 차분함"),
             ("Yura", "F7wT70V3u09d2rY9pNa6", "청년 · 서울 내레이션"),
             ("AnnaKim", "uyVNoMrnUku1dZyVEXwD", "청년 · 이야기체")]
VOICES = {n.lower(): i for n, i, _ in KO_MALE + KO_FEMALE}


class ElevenError(RuntimeError):
    def __init__(self, msg, code=None):
        super().__init__(msg)
        self.code = code


def _read_env(path: Path) -> dict:
    out = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                out[k.strip()] = v.split("#", 1)[0].strip().strip('"').strip("'")
    return out


def config() -> dict:
    cfg = {}
    for p in (SKILL_DIR / ".env.local", SKILL_DIR / ".env"):
        for k, v in _read_env(p).items():
            cfg.setdefault(k, v)
    for k, v in os.environ.items():
        if k.startswith(("ELEVEN", "TTS_")):
            cfg[k] = v
    return cfg


def key() -> str:
    k = config().get("ELEVENLABS_API_KEY")
    if not k:
        raise ElevenError("ELEVENLABS_API_KEY 없음 — 스킬 폴더 .env.local 에 넣어 주세요.")
    return k


def voice_id(v: str | None) -> str:
    v = (v or config().get("ELEVEN_TTS_VOICE") or "Minho").strip()
    if v.lower() in VOICES:
        return VOICES[v.lower()]
    if len(v) == 20 and v.isalnum():
        return v
    print("[eleven] '%s' 는 알 수 없는 목소리 → Minho 사용" % v)
    return VOICES["minho"]


def _post(path: str, body: dict, timeout=300, retries=2) -> bytes:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    for attempt in range(retries + 1):
        req = urllib.request.Request(API + path, data=data, method="POST",
                                     headers={"xi-api-key": key(), "Content-Type": "application/json",
                                              "Accept": "audio/mpeg"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:400]
            if e.code in (429, 500, 502, 503) and attempt < retries:
                time.sleep(4 * (attempt + 1))
                continue
            raise ElevenError("ElevenLabs %s %s: %s" % (e.code, path.split("?")[0], msg), e.code)
        except urllib.error.URLError as e:
            if attempt < retries:
                time.sleep(4 * (attempt + 1))
                continue
            raise ElevenError("ElevenLabs 연결 실패: %s" % e)
    raise ElevenError("ElevenLabs 재시도 초과")


def _ffmpeg() -> str:
    sys.path.insert(0, str(SKILL_DIR / "scripts"))
    import toolpaths  # noqa: E402
    return toolpaths.ffmpeg() or "ffmpeg"


def _save(audio: bytes, out_path: str, mono=True):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == ".mp3":
        out.write_bytes(audio)
        return str(out)
    tmp = out.with_suffix(".src.mp3")
    tmp.write_bytes(audio)
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100"]
    if mono:
        cmd += ["-ac", "1"]
    subprocess.run(cmd + [str(out)], check=True)
    tmp.unlink(missing_ok=True)
    return str(out)


def tts(text: str, out_path: str, voice=None, model=None, prev_text="", next_text="") -> str:
    """한 문장 TTS → out_path(wav/mp3). 앞뒤 문장으로 억양 연결, 한국어 강제(지원하는 모델만)."""
    cfg = config()
    model = model or cfg.get("ELEVEN_TTS_MODEL") or "eleven_v4_turbo"
    f = lambda k, d: float(cfg.get(k) or d)
    body = {"text": text, "model_id": model,
            "voice_settings": {"stability": f("ELEVEN_TTS_STABILITY", 0.5),
                               "similarity_boost": f("ELEVEN_TTS_SIMILARITY", 0.75),
                               "style": f("ELEVEN_TTS_STYLE", 0.0),
                               "speed": max(0.7, min(1.2, f("ELEVEN_TTS_SPEED", 1.0)))},
            "language_code": cfg.get("ELEVEN_TTS_LANG") or "ko"}
    if prev_text:
        body["previous_text"] = prev_text[-1000:]
    if next_text:
        body["next_text"] = next_text[:1000]
    path = "/v1/text-to-speech/%s?output_format=mp3_44100_128" % voice_id(voice)
    try:
        audio = _post(path, body)
    except ElevenError as e:
        # 모델에 따라 language_code / previous_text 를 안 받는 경우가 있다 → 빼고 한 번 더
        if e.code in (400, 422):
            for k in ("language_code", "previous_text", "next_text"):
                body.pop(k, None)
            audio = _post(path, body)
        else:
            raise
    out = _save(audio, out_path)
    # eleven_v4_turbo 는 voice_settings.speed 를 무시한다(실측: 0.8→4.40s, 1.2→4.48s).
    # 그래서 말 빠르기는 생성 뒤 ffmpeg atempo(음높이 유지)로 맞춘다. 추가 크레딧 없음.
    tempo = float(cfg.get("ELEVEN_TTS_TEMPO") or 1.0)
    if abs(tempo - 1.0) > 1e-3:
        apply_tempo(out, tempo)
    return out


def apply_tempo(path: str, tempo: float):
    """음높이를 유지한 채 재생 속도만 바꾼다(0.5~2.0). 같은 파일에 덮어쓴다."""
    p = Path(path)
    tmp = p.with_name(p.stem + ".tempo" + p.suffix)
    subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", str(p),
                    "-af", "atempo=%.3f" % max(0.5, min(2.0, tempo)), str(tmp)], check=True)
    tmp.replace(p)


def sfx(prompt: str, out_path: str, duration: float | None = None, influence: float = 0.6) -> str:
    """효과음 생성(영어 묘사가 잘 됨). duration 0.5~30초, 없으면 자동."""
    body = {"text": prompt, "prompt_influence": influence}
    if duration:
        body["duration_seconds"] = max(0.5, min(30.0, float(duration)))
    return _save(_post("/v1/sound-generation?output_format=mp3_44100_128", body), out_path, mono=False)


def music(prompt: str, out_path: str, length_ms: int = 120000, instrumental: bool = True) -> str:
    """배경음악 생성(Eleven Music). 요금제에 따라 막혀 있을 수 있다 → ElevenError(403 등)."""
    body = {"prompt": prompt, "music_length_ms": int(length_ms), "model_id": "music_v1"}
    if instrumental:
        body["force_instrumental"] = True
    return _save(_post("/v1/music?output_format=mp3_44100_128", body, timeout=600), out_path, mono=False)
