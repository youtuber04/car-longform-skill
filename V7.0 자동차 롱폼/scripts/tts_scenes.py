#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scenes.json 의 모든 씬 내레이션을 한 번에 TTS 생성.
엔진은 .env 의 KIE_TTS_MODEL 로 정한다(이 스킬 기본: elevenlabs/text-to-speech-multilingual-v2).

- 출력: OUT/audio/NN.wav (씬 id 기준, 2자리)
- 이미 있고 0바이트가 아니면 건너뜀(재과금 방지)
- 생성 후 scenes.json 의 각 씬 "audio" 를 "audio/NN.wav" 로 채워 저장

CLI:
  python tts_scenes.py <OUT_dir> --voice Charon
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "engines"))
import engine_kie as E  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def run(out_dir: Path, voice: str | None, workers: int = 4, rounds: int = 3, engine: str | None = None):
    """병렬(workers)로 만들고, 실패분은 rounds 번까지 다시 돌린다(성공분은 재사용 — 재과금 없음).
    kie.ai 가 느릴 때 한 번에 하나씩 하면 126문장에 몇 시간 걸렸다(응답 시간 초과 반복, 2026-10-23)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    scenes_path = out_dir / "scenes.json"
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    voice = voice or data.get("voice")
    # 목소리 AI 선택(2026-11-05, PHASE 0 에서 물어 scenes.json "tts_engine" 에 기록):
    #   basic(기본 유료 서버 — 내부적으로 기존 엔진) / qwen3(무료·내 컴퓨터 GPU) / gemini(사용자 본인 Google API 키 직접)
    #   ※ 사용자에게 기본 엔진의 업체 이름을 보여주지 않는다(사용자 지시 2026-11-05) — 화면엔 '기본 목소리'로만.
    engine = (engine or data.get("tts_engine") or "basic").lower()
    if engine == "kie":
        engine = "basic"
    print("목소리 AI:", {"basic": "기본 목소리 (%s)" % (voice or "Charon"),
                         "qwen3": "무료 · 내 컴퓨터 Qwen3 (%s, %s)" % (data.get("tts_voice") or "sohee", data.get("tts_size") or "1.7B"),
                         "gemini": "내 API 키 · Google Gemini (%s)" % (voice or "Charon")}.get(engine, engine), flush=True)
    adir = out_dir / "audio"
    adir.mkdir(parents=True, exist_ok=True)

    scenes = data.get("scenes", [])
    # 읽기 사전(사용자 지시 2026-10-28): 자막은 narration 그대로, TTS 만 읽는 법으로 바꿔 읽힌다.
    #   scenes.json 최상위 "pronounce": {"디카스1": "디카스원"} (긴 키부터 치환) · 씬별 "tts_text" 가 있으면 그걸 우선.
    pron = sorted((data.get("pronounce") or {}).items(), key=lambda kv: -len(kv[0]))

    def _say(s):
        t = (s.get("tts_text") or s.get("narration") or "").strip()
        for k, v in pron:
            t = t.replace(k, v)
        return t
    texts = [_say(s) for s in scenes]
    jobs, skipped = [], 0
    for idx, sc in enumerate(scenes):
        narration = texts[idx]
        if not narration:
            continue
        name = "%02d.wav" % int(sc.get("id"))
        out = adir / name
        sc["audio"] = "audio/" + name
        if out.is_file() and out.stat().st_size > 0 and engine != "basic":
            skipped += 1
            continue
        if out.is_file() and out.stat().st_size > 0:
            # 2026-10-25: 이미 있는 파일도 음질(잡음) 검사 — 깨진 목소리면 다시 만든다
            if E.crackle_rate(out) <= float(E._cfg().get("KIE_TTS_CRACKLE_MAX") or 3.0):
                skipped += 1
                continue
            print("re   %s  잡음 %.1f/초 → 다시 생성" % (name, E.crackle_rate(out)), flush=True)
            out.unlink()
        # ElevenLabs: 앞뒤 문장을 함께 넘겨 씬 경계에서 억양이 끊기지 않게(Gemini 는 무시)
        prev_text = " ".join(t for t in texts[max(0, idx - 2):idx] if t)
        next_text = " ".join(t for t in texts[idx + 1:idx + 3] if t)
        jobs.append((name, narration, out, prev_text, next_text))

    if engine == "qwen3":   # 로컬 GPU — 모델을 한 번만 불러와 순서대로 만든다(병렬 불가)
        import engine_qwen3 as Q
        Q.run_batch([(j[1], j[2]) for j in jobs], speaker=data.get("tts_voice") or "sohee",
                    size=data.get("tts_size") or "1.7B")
        scenes_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        miss = [j[0] for j in jobs if not j[2].is_file()]
        print("\n== TTS(Qwen3): 생성 %d / 건너뜀 %d / 실패 %d ==" % (len(jobs) - len(miss), skipped, len(miss)))
        return
    if engine == "gemini":
        import engine_gemini_direct as G

    def one(job):
        name, narration, out, pt, nt = job
        tmp = out.with_suffix(".part.wav")
        if engine == "gemini":
            G.tts(narration, str(tmp), voice=voice or "Charon")
            tmp.replace(out)
            return name
        E.tts(narration, str(tmp), voice=voice, verbose=False, prev_text=pt, next_text=nt)
        tmp.replace(out)
        return name

    made, pending = 0, jobs
    for r in range(1, rounds + 1):
        if not pending:
            break
        failed = []
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            futs = {ex.submit(one, j): j for j in pending}
            for f in as_completed(futs):
                j = futs[f]
                try:
                    print("ok   %s  (%s)" % (f.result(), voice or "기본"), flush=True)
                    made += 1
                except Exception as e:
                    print("fail %s  %s" % (j[0], str(e)[:160]), flush=True)
                    failed.append(j)
        pending = failed
        if pending and r < rounds:
            print("-- %d개 실패 → %d차 재시도" % (len(pending), r + 1), flush=True)

    # audio 경로 채운 scenes.json 저장
    scenes_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n== TTS: 생성 %d / 건너뜀 %d / 실패 %d ==" % (made, skipped, len(pending)))
    if pending:
        print("실패분은 다시 실행하면 성공분은 재사용하고 실패분만 재시도합니다.")


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--voice", default=None, help="보이스명(예: Charon). 없으면 scenes.voice/.env")
    ap.add_argument("--workers", type=int, default=4, help="동시에 만들 개수(기본 4)")
    ap.add_argument("--rounds", type=int, default=3, help="실패분 재시도 횟수(기본 3)")
    ap.add_argument("--engine", choices=["basic", "kie", "qwen3", "gemini"], default=None,
                    help="목소리 AI(없으면 scenes.json tts_engine, 그것도 없으면 basic)")
    a = ap.parse_args()
    run(Path(a.out_dir), a.voice, a.workers, a.rounds, a.engine)


if __name__ == "__main__":
    _main()
