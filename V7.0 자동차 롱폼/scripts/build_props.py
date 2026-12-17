#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scenes.json → Remotion props.json 조립기.

입력: OUT/scenes.json (클로드가 작성) + OUT/audio/*.wav(TTS) + OUT/media/*(사진/영상).
처리:
  1) 각 씬 오디오 길이(ffprobe) → 그 씬의 화면 길이(frames)
  2) 내레이션 단어 타이밍(Vosk align) → 하단 카라오케 자막용 words
  3) media/audio 파일을 remotion/public/ 로 복사(staticFile 로 참조되게)
  4) 누적 시작프레임 계산 → remotion/src/props.json 작성
그러면 `npx remotion studio` 로 편집 / `npx remotion render` 로 출력.

scenes.json 예시는 references/scenes-schema.md 참고.

CLI:
  python build_props.py <OUT_dir>
  python build_props.py <OUT_dir> --no-align     # 자막 싱크 생략(음절 비례)
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import toolpaths  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILL_DIR = HERE.parent
REMOTION = SKILL_DIR / "remotion"
PUBLIC = REMOTION / "public"
PROPS_OUT = REMOTION / "src" / "props.json"


def ffprobe_dur(path: Path) -> float:
    pb = toolpaths.ffprobe()
    if not pb:
        raise SystemExit("ffprobe 를 찾을 수 없습니다. (toolpaths)")
    r = subprocess.run(
        [pb, "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _copy_into_public(src_str: str, out_dir: Path, subdir: str) -> str | None:
    """src(상대=OUT기준 또는 절대)를 public/ 로 복사하고 public 상대경로 반환."""
    if not src_str:
        return None
    src = Path(src_str)
    if not src.is_absolute():
        src = out_dir / src_str
    if not src.is_file():
        print("  [warn] 파일 없음:", src)
        # 그래도 참조 경로는 유지(나중에 넣으면 보임)
        rel = src_str if not Path(src_str).is_absolute() else "%s/%s" % (subdir, Path(src_str).name)
        return rel.replace("\\", "/")
    # public 상대경로: 원래 상대경로 유지, 절대경로면 subdir/basename
    if Path(src_str).is_absolute():
        rel = "%s/%s" % (subdir, src.name)
    else:
        rel = src_str.replace("\\", "/")
    dst = PUBLIC / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return rel


def build(out_dir: Path, do_align: bool = True) -> dict:
    scenes_path = out_dir / "scenes.json"
    data = json.loads(scenes_path.read_text(encoding="utf-8"))

    fmt = data.get("format", {})
    width = int(fmt.get("width", data.get("width", 1920)))
    height = int(fmt.get("height", data.get("height", 1080)))
    fps = int(fmt.get("fps", data.get("fps", 30)))
    subtitles = bool(data.get("subtitles", True))

    align = None
    if do_align:
        try:
            import align as _align  # noqa: E402
            align = _align
        except Exception as e:
            print("[info] align 사용 불가(자막 싱크 생략):", str(e)[:120])

    out_scenes = []
    cursor = 0
    for sc in data.get("scenes", []):
        sid = sc.get("id", len(out_scenes) + 1)
        narration = (sc.get("narration") or "").strip()

        # 1) 오디오 길이 → dur(frames)
        audio_rel = _copy_into_public(sc.get("audio", ""), out_dir, "audio") if sc.get("audio") else None
        dur_sec = None
        if audio_rel:
            apath = PUBLIC / audio_rel
            if apath.is_file():
                dur_sec = ffprobe_dur(apath)
        if not dur_sec or dur_sec <= 0:
            dur_sec = float(sc.get("dur_sec", 4.0))  # 오디오 없으면 기본 4초(또는 지정)
        dur_frames = max(1, round(dur_sec * fps))

        # 2) 미디어 복사
        media_in = sc.get("media", {}) or {}
        media_rel = _copy_into_public(media_in.get("src", ""), out_dir, "media")
        start_from = media_in.get("startFrom")
        if start_from is None and media_in.get("start_sec") is not None:
            start_from = round(float(media_in["start_sec"]) * fps)
        media_out = {
            "type": media_in.get("type", "ai_image"),
            "src": media_rel or media_in.get("src", ""),
            "motion": media_in.get("motion", "kenburns_in"),
        }
        if start_from:
            media_out["startFrom"] = int(start_from)
        # 클립이 씬보다 짧을 때 prepare_footage 가 정한 슬로모 배율(검은 화면/정지 방지)
        if media_in.get("rate") and float(media_in["rate"]) < 1.0:
            media_out["rate"] = round(float(media_in["rate"]), 3)

        # 3) 자막 단어 타이밍
        words = sc.get("words")
        if words is None and narration and audio_rel and align:
            apath = PUBLIC / audio_rel
            toks = narration.split()
            try:
                spans = align.align(str(apath), toks, dur_sec)
                words = [{"text": t, "start": round(s, 3), "end": round(e, 3)}
                         for t, (s, e) in zip(toks, spans)]
            except Exception as e:
                print("  [warn] align 실패 scene %s: %s" % (sid, str(e)[:100]))
                words = []
        words = words or []

        # 4) 효과음(audio_fx.py 가 배치) — 씬 안 at 초에 재생
        sfx_out = []
        for s in sc.get("sfx") or []:
            rel = _copy_into_public(s.get("src", ""), out_dir, "sfx")
            if rel and float(s.get("at", 0)) < dur_sec:
                sfx_out.append({"src": rel, "at": float(s.get("at", 0)),
                                "volume": float(s.get("volume", 0.35)), "name": s.get("name", "")})

        out_scenes.append({
            "id": sid,
            "start": cursor,
            "dur": dur_frames,
            "media": media_out,
            "audio": audio_rel,
            "narration": narration,
            "words": words,
            "cards": sc.get("cards", []),
            "sfx": sfx_out,
        })
        cursor += dur_frames
        print("scene %-3s  %5.2fs  %4df  media=%s%s"
              % (sid, dur_sec, dur_frames, media_out["type"],
                 "" if (PUBLIC / media_out["src"]).is_file() else "  [미디어 없음]"))

    props = {
        "width": width,
        "height": height,
        "fps": fps,
        "durationInFrames": max(1, cursor),
        "title": data.get("title", ""),
        "subtitles": subtitles,
        # 자막은 항상 한 줄. 한 줄 최대 글자수(공백 포함). 60px 굵은 고딕 기준 22자가 1920 폭에 여유 있게 들어감
        "subtitleMaxChars": int(data.get("subtitleMaxChars", 22)),
        **({"theme": data["theme"]} if data.get("theme") else {}),   # "clean" → 화이트+파랑 자막
        "scenes": out_scenes,
    }
    # 배경음악(audio_fx.py) — 영상 전체 반복, 내레이션보다 작게
    if (data.get("bgm") or {}).get("src"):
        rel = _copy_into_public(data["bgm"]["src"], out_dir, "audio")
        if rel and (PUBLIC / rel).is_file():
            props["bgm"] = {"src": rel, "volume": float(data["bgm"].get("volume", 0.1))}
    PROPS_OUT.parent.mkdir(parents=True, exist_ok=True)
    PROPS_OUT.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    total = cursor / fps
    print("\n== props.json 작성 완료 ==")
    print("  씬 %d개 / 총 %.1f초 (%d frames @ %dfps) / %dx%d"
          % (len(out_scenes), total, cursor, fps, width, height))
    print("  ->", PROPS_OUT)
    print("  편집:  cd remotion && npx remotion studio")
    print("  렌더:  cd remotion && npx remotion render NewsVideo out/news.mp4 --codec=h264")
    return props


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir", help="scenes.json 이 있는 작업 폴더(OUT)")
    ap.add_argument("--no-align", action="store_true", help="Vosk 자막 싱크 생략")
    a = ap.parse_args()
    build(Path(a.out_dir), do_align=not a.no_align)


if __name__ == "__main__":
    _main()
