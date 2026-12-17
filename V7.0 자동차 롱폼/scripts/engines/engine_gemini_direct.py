# -*- coding: utf-8 -*-
"""사용자 본인 API 키로 Google Gemini TTS 를 직접 호출(2026-11-05 사용자 지시 — kie 를 거치지 않음).
키: 스킬 폴더 .env.local 의 GEMINI_API_KEY (사용자가 메모장으로 직접 넣는다. 채팅·로그에 출력 금지).
목소리: kie 와 같은 Gemini 목소리 이름(Charon 등). 모델: .env 의 GEMINI_TTS_MODEL(기본 gemini-2.5-flash-preview-tts).
요금은 사용자 Google 계정으로 청구된다. 결과: 24kHz 16bit 모노 wav."""
import base64
import json
import os
import time
import urllib.request
import wave
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]


def _env(name):
    for f in (SKILL / ".env.local", SKILL / ".env"):
        if f.is_file():
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith(name + "="):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if v:
                        return v
    return os.environ.get(name)


def has_key():
    return bool(_env("GEMINI_API_KEY"))


def tts(text, out_path, voice="Charon", tries=4):
    key = _env("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY 가 없습니다 — 스킬 폴더 .env.local 에 GEMINI_API_KEY=... 를 직접 넣어 주세요.")
    model = _env("GEMINI_TTS_MODEL") or "gemini-2.5-flash-preview-tts"
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice or "Charon"}}}}}
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                         headers={"Content-Type": "application/json", "x-goog-api-key": key})
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            pcm = base64.b64decode(j["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            with wave.open(str(out_path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(pcm)
            return out_path
        except Exception as e:   # 키 내용은 절대 출력하지 않는다
            last = e
            time.sleep(3 * (k + 1))
    raise RuntimeError("Gemini 직접 TTS 실패: %s" % str(last)[:200])
