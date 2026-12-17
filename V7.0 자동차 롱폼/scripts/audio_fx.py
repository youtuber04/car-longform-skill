#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배경음악 + 효과음 — 기본은 무료 Mixkit(AUDIO_SOURCE=free), 선택으로 ElevenLabs. scenes.json 에 자동 배치.

1) 효과음 라이브러리: SKILL_DIR/assets/sfx/<이름>.mp3 (없으면 한 번만 생성, 다음 영상부터 재사용)
2) 씬별 배치(scenes.json 의 scene["sfx"] = [{name, src, at, volume}]):
   - 모션 카드는 card_templates.py 의 실제 애니메이션 시각에 맞춘다
       counter: tick(숫자 올라감) / compare: whoosh → pop(강조 카드)
       list: whoosh → 항목마다 pop / quote: whoosh → type / headline: marker(형광펜)
       ※ impact·ding 은 사용 금지(2026-10-23 사용자 지시: 거슬림) — BANNED_SFX
       kinetic: 단어마다 pop
   - 중간중간: 섹션이 바뀌는 첫 씬 riser, 국물·뚝배기 클로즈업 bubble, 가게·줄·거리 장면 crowd(간격 두고)
3) 배경음악: OUT/audio/bgm.mp3 (Eleven Music, 연주곡) → scenes.json "bgm": {src, volume}
   영상 전체에 반복 재생, 내레이션보다 훨씬 작게(기본 0.10).

CLI:
  python audio_fx.py <OUT>                       # 라이브러리 확인/생성 + 배치 + 배경음악(없을 때만)
  python audio_fx.py <OUT> --bgm-prompt "..."    # 배경음악 분위기 지정
  python audio_fx.py <OUT> --no-bgm / --no-sfx / --force-bgm
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "engines"))
import toolpaths  # noqa: E402
import eleven_client as EL  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

SKILL_DIR = HERE.parent
LIB_DIR = SKILL_DIR / "assets" / "sfx"

# 이름: (ElevenLabs 효과음 프롬프트(영어가 잘 됨), 길이초, 기본 볼륨)
LIB = {
    "whoosh": ("quick clean airy whoosh swipe, modern motion graphics card sliding in, no music", 0.8, 0.42),
    "pop": ("soft short bubbly user interface pop click, clean and modern", 0.5, 0.32),
    "tick": ("fast digital number counter ticking up, rapid soft clicks, clean interface sound", 1.2, 0.26),
    "marker": ("marker pen highlight swipe stroke on paper, quick", 0.6, 0.32),
    "riser": ("short airy cinematic riser swoosh into a transition, subtle", 1.5, 0.30),
    "type": ("soft typewriter keystrokes, a few quick keys", 1.2, 0.26),
    "bubble": ("hot korean stew bubbling and simmering in a stone pot, close up, gentle", 4.0, 0.16),
    "crowd": ("busy korean restaurant ambience, people chatting softly, dishes clinking", 5.0, 0.13),
}
# 사용자 지시(2026-10-23): impact(쿵)·ding(띵) 효과음은 이 스킬에서 절대 쓰지 않는다. 받지도, 복사하지도, 배치하지도 않는다.
BANNED_SFX = {"impact", "ding"}
# CC0 효과음 우선(2026-10-24, sound-effects 스킬 default_kit — github Barty-Bart/motion-graphics, Freesound CC0):
# 같은 이름의 Mixkit 파일 대신 이걸 OUT/sfx 에 복사한다. 출처는 assets/sfx_cc0/sources.json.
CC0_DIR = SKILL_DIR / "assets" / "sfx_cc0"
CC0_NAMES = {"whoosh", "pop", "riser", "click"}
_PEAK = {}


def _peak(p: Path) -> float:
    """효과음 파일에서 가장 큰 소리가 나는 시각(초). 효과음은 '피크'가 화면 동작에 맞아야 한다(sound-effects 스킬 규칙)."""
    if p in _PEAK:
        return _PEAK[p]
    try:
        import array
        raw = subprocess.run([toolpaths.ffmpeg(), "-v", "error", "-i", str(p), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                             capture_output=True).stdout
        a = array.array("h", raw)
        i = max(range(len(a)), key=lambda k: abs(a[k])) if a else 0
        _PEAK[p] = i / 8000.0
    except Exception:
        _PEAK[p] = 0.0
    return _PEAK[p]
FOOD_RE = re.compile(r"찌개|국밥|국물|뚝배기|수육|라멘|설렁탕|stew|soup|bowl|broth|ramen|gukbap", re.I)
CROWD_RE = re.compile(r"줄|인파|거리|손님|매장|가게|식당|crowd|line|street|diners|restaurant", re.I)
DEFAULT_BGM = ("warm upbeat documentary background music, light acoustic guitar and soft piano, gentle percussion, "
               "curious and positive mood about korean food culture, steady tempo, instrumental, no vocals")


def _dur(p: Path) -> float:
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


# ---- 무료 소스(기본): Mixkit — 키·비용 없음, 상업 이용 무료, 출처 표기 불필요(Mixkit License) ----
# 2026-10-23 사용자 지시: 배경음악·효과음은 ElevenLabs 대신 무료 소스. 스킬 .env 의 AUDIO_SOURCE=free|elevenlabs
sys.path.insert(0, str(HERE / "vendor"))
FREE_LIB_DIR = SKILL_DIR / "assets" / "sfx_mixkit"
# 이름: Mixkit 검색어 후보(앞에서부터, 영어 한 단어~두 단어가 잘 됨)
# 이름: Mixkit 카테고리(분류 페이지 주소의 slug, 앞에서부터 시도). 검색창(?q=)은 무시되고 늘 같은 결과가 나와서
# 분류 페이지를 쓴다(2026-10-23 확인: stock-fetch 의 mixkit 검색은 모든 검색어에 같은 213번 효과음을 줬다).
FREE_Q = {
    "whoosh": ["whoosh", "swoosh", "transition"],
    "pop": ["pop", "click"],
    "tick": ["clock", "click"],
    "marker": ["swoosh", "click"],
    "riser": ["transition", "whoosh"],
    "type": ["typewriter", "keyboard"],
    "bubble": ["bubbles", "cooking"],
    "crowd": ["crowd", "applause"],
}
DEFAULT_BGM_QUERY = "mood/uplifting"   # 예: pop, electronica, hip-hop, mood/energetic, mood/happy, mood/dramatic


def _audio_source() -> str:
    for p in (SKILL_DIR / ".env",):
        try:
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("AUDIO_SOURCE="):
                    return line.split("=", 1)[1].split("#")[0].strip().lower() or "free"
        except OSError:
            pass
    return "free"


def _mixkit(slug: str, kind: str, limit: int = 12):
    """Mixkit 분류 페이지에서 파일 주소를 페이지 순서(인기순)대로. kind: sfx | music."""
    import re as _re
    import stock_fetch as SF
    base = "https://mixkit.co/free-sound-effects/" if kind == "sfx" else "https://mixkit.co/free-stock-music/"
    try:
        page = SF._get(base + slug.strip("/") + "/", timeout=30).decode("utf-8", "replace")
    except Exception:
        return []
    out = []
    for m in _re.finditer(r'https://assets\.mixkit\.co/[^"\\]+\.(?:mp3|wav)', page):
        u = m.group(0)
        if (kind == "sfx") == ("/sfx/" in u) and u not in out:
            out.append(u)
        if len(out) >= limit:
            break
    return out


def _fetch(url: str, dst: Path):
    import stock_fetch as SF
    dst.write_bytes(SF._get(url, timeout=180))


def _finish(raw: Path, out: Path, max_sec: float | None, loud: float):
    """자르기 + 페이드 + 음량 맞추기 → mp3."""
    d = _dur(raw)
    cut = min(d, max_sec) if max_sec else d
    fo = max(0.05, min(0.4, cut * 0.25))
    af = "afade=t=out:st=%.2f:d=%.2f,loudnorm=I=%.0f:TP=-2:LRA=11" % (max(0.0, cut - fo), fo, loud)
    subprocess.run([toolpaths.ffmpeg(), "-y", "-loglevel", "error", "-i", str(raw), "-t", "%.2f" % cut,
                    "-af", af, "-ar", "44100", "-ac", "2", "-b:a", "192k", str(out)], check=True)


def ensure_free_library(names=None):
    FREE_LIB_DIR.mkdir(parents=True, exist_ok=True)
    src_log = FREE_LIB_DIR / "sources.json"
    log = json.loads(src_log.read_text(encoding="utf-8")) if src_log.is_file() else {}
    for name in names or LIB:
        f = FREE_LIB_DIR / ("%s.mp3" % name)
        if f.is_file() and f.stat().st_size > 0:
            continue
        _, dur, _ = LIB[name]
        got = None
        used = {v.get("url") for v in log.values()}
        for q in FREE_Q.get(name, [name]):
            for url in _mixkit(q, "sfx"):
                if url in used:
                    continue
                raw = FREE_LIB_DIR / ("_%s_raw.mp3" % name)
                try:
                    _fetch(url, raw)
                    d0 = _dur(raw)
                    ok = (d0 >= dur * 0.8 if name in ("bubble", "crowd") else
                          0.15 <= d0 <= max(3.0, dur * 3) and (d0 >= 0.6 or name not in ("type", "tick")))
                    if ok:
                        got = (q, url, raw)
                        break
                except Exception:
                    continue
            if got:
                break
        if not got:
            print("  ⚠ 무료 효과음 못 찾음: %s (그 효과음은 건너뜀)" % name)
            continue
        q, url, raw = got
        _finish(raw, f, dur * 1.6 if name not in ("bubble", "crowd") else dur, -18)
        raw.unlink(missing_ok=True)
        log[name] = {"query": q, "url": url, "license": "Mixkit License (free for commercial use, no attribution)"}
        print("sfx 받음(Mixkit): %s ← '%s' (%.1fs)" % (f.name, q, _dur(f)))
    src_log.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")


def free_bgm(query: str, out: Path) -> dict:
    """Mixkit 무료 음악 1곡(90초 이상 우선) → 음량 맞춰 out(mp3). 반환: 출처 정보."""
    cands = _mixkit(query, "music", 8) or _mixkit(DEFAULT_BGM_QUERY, "music", 8)
    best = None
    for url in cands:
        raw = out.with_name("_bgm_raw.mp3")
        try:
            _fetch(url, raw)
        except Exception:
            continue
        d = _dur(raw)
        if d >= 90 or best is None:
            best = (url, d)
            raw.replace(out.with_name("_bgm_pick.mp3"))
        if d >= 90:
            break
    if not best:
        raise RuntimeError("Mixkit 무료 배경음악을 찾지 못했습니다: " + query)
    pick = out.with_name("_bgm_pick.mp3")
    _finish(pick, out, None, -20)
    pick.unlink(missing_ok=True)
    out.with_name("_bgm_raw.mp3").unlink(missing_ok=True)
    return {"source": "mixkit", "query": query, "url": best[0],
            "license": "Mixkit License (free for commercial use, no attribution)"}


def ensure_library(names=None):
    if _audio_source() != "elevenlabs":
        return ensure_free_library(names)
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    for name in names or LIB:
        f = LIB_DIR / ("%s.mp3" % name)
        if f.is_file() and f.stat().st_size > 0:
            continue
        prompt, dur, _ = LIB[name]
        EL.sfx(prompt, str(f), duration=dur)
        print("sfx 생성: %s (%.1fs)" % (f.name, _dur(f)))


# ---- card_templates.py 와 같은 타이밍 공식 ----
def _counter_count(D):
    return round(min(1.1, max(0.6, D * 0.3)), 2)


def place(scene: dict, D: float, prev_section: str | None, last_amb: int, idx: int):
    """씬 하나의 효과음 목록. (목록, 이 씬에 배경 효과음을 넣었으면 idx)"""
    out = []
    add = lambda n, at, vol=None: out.append({"name": n, "src": "sfx/%s.mp3" % n,
                                              "at": round(max(0.0, at), 2), "volume": vol or LIB[n][2]})
    m = scene.get("media") or {}
    v = m.get("vars") or {}
    kind = m.get("kind") if m.get("type") == "motion" else None
    new_section = prev_section is not None and scene.get("section") != prev_section
    if kind == "counter":
        c = _counter_count(D)
        add("tick", 0.12)
    elif kind == "compare":
        add("whoosh", 0.0)
        add("pop", 0.52)
    elif kind == "list":
        n = min(4, len(v.get("items") or []))
        gap = min(0.28, max(0.14, (D * 0.45) / max(1, n)))
        add("whoosh", 0.0)
        for i in range(n):
            add("click", 0.16 + gap * i, 0.30)   # 항목마다 짧은 클릭(같은 pop 연타는 '싸구려 삑' 소리가 났다)
    elif kind == "quote":
        add("whoosh", 0.0)
        add("type", 0.16)
    elif kind == "headline":
        words = str(v.get("text", "")).split()
        add("marker", 0.12 + 0.07 * len(words))
    elif kind == "chapter":
        add("whoosh", 0.0, 0.36)
    elif kind == "kinetic":
        words = str(v.get("text", "")).split()
        step = min(D * 0.55, 0.32 * len(words)) / max(1, len(words))
        # 한 동작에 소리 하나(sound-effects 스킬): 단어마다 pop 하던 것을 강조 단어 착지 한 번으로
        add("pop", 0.02 + step * (len(words) - 1), 0.28)
    # 중간중간: 섹션 전환(모션 효과음이 없는 씬에만), 실사 분위기음(4씬 간격 이상)
    if new_section and not out:
        add("riser", 0.0)
    if not kind and idx - last_amb >= 4 and D >= 3.0:
        memo = "%s %s" % (m.get("query", ""), m.get("clip", ""))
        if FOOD_RE.search(memo):
            add("bubble", 0.0)
            return out, idx
        if CROWD_RE.search(memo):
            add("crowd", 0.0)
            return out, idx
    return out, last_amb


def run(out_dir: Path, bgm=True, sfx=True, bgm_prompt=None, force_bgm=False, bgm_sec=180, bgm_volume=0.10,
        bgm_query=None):
    sp = out_dir / "scenes.json"
    data = json.loads(sp.read_text(encoding="utf-8"))
    if data.get("no_sfx"):
        # PHASE 0 '모션그래픽 효과음 삽입 X' — 효과음을 모두 빼고 현장음(natsound)만 남긴다
        sfx = False
        for sc in data.get("scenes", []):
            sc["sfx"] = [s for s in sc.get("sfx") or [] if s.get("name") == "natsound"]
        print("효과음: 삽입 안 함(no_sfx)")
    if sfx:
        ensure_library()
        (out_dir / "sfx").mkdir(exist_ok=True)
        lib = LIB_DIR if _audio_source() == "elevenlabs" else FREE_LIB_DIR
        for f in lib.glob("*.mp3"):
            if f.stem in BANNED_SFX:
                continue
            if f.stem in CC0_NAMES and (CC0_DIR / f.name).is_file():
                f = CC0_DIR / f.name                       # CC0 판이 있으면 그걸로
            dst = out_dir / "sfx" / f.name
            if not dst.is_file() or dst.stat().st_size != f.stat().st_size:
                shutil.copy2(f, dst)
        for n in CC0_NAMES:                                # Mixkit 에 없는 이름(click 등)도 CC0 에서
            f = CC0_DIR / ("%s.mp3" % n)
            dst = out_dir / "sfx" / f.name
            if f.is_file() and (not dst.is_file() or dst.stat().st_size != f.stat().st_size):
                shutil.copy2(f, dst)
        prev, last_amb, cnt = None, -99, {}
        for i, sc in enumerate(data.get("scenes", [])):
            if sc.get("natsound"):
                # 현장음 씬(내레이션 없이 소스 원본 소리)은 효과음을 얹지 않고 natural_sound.py 가 넣은 현장음만 둔다
                sc["sfx"] = [s for s in sc.get("sfx") or [] if s.get("name") == "natsound"]
                prev = sc.get("section")
                continue
            a = out_dir / (sc.get("audio") or "")
            D = _dur(a) if sc.get("audio") and a.is_file() else float(sc.get("dur_sec", 4))
            sc["sfx"], last_amb = place(sc, D, prev, last_amb, i)
            # 라이브러리에 없는 효과음(무료 소스에서 못 찾은 것)은 빼서 렌더가 깨지지 않게
            sc["sfx"] = [x for x in sc["sfx"] if (out_dir / x["src"]).is_file() and x["name"] not in BANNED_SFX]
            for x in sc["sfx"]:                            # 피크를 화면 동작 시각에 맞춘다(짧은 효과음만, 0.35초 이내)
                pk = _peak(out_dir / x["src"])
                if 0 < pk <= 0.35:
                    x["at"] = round(max(0.0, x["at"] - pk), 3)
            prev = sc.get("section")
            for s in sc["sfx"]:
                cnt[s["name"]] = cnt.get(s["name"], 0) + 1
        print("효과음 배치: %s" % ", ".join("%s %d" % kv for kv in sorted(cnt.items())))
    if data.get("no_bgm"):
        bgm = False            # scenes.json 에 no_bgm: true 면 배경음악 없음(사용자가 빼 달라고 한 영상)
    if not bgm:
        data.pop("bgm", None)
    if bgm:
        f = out_dir / "audio" / "bgm.mp3"
        if force_bgm or not f.is_file():
            f.parent.mkdir(parents=True, exist_ok=True)
            if _audio_source() == "elevenlabs":
                prompt = bgm_prompt or data.get("bgm_prompt") or DEFAULT_BGM
                EL.music(prompt, str(f), length_ms=int(bgm_sec * 1000))
                data["bgm_credit"] = {"source": "elevenlabs", "prompt": prompt}
                print("배경음악 생성: %s (%.0f초)" % (f.name, _dur(f)))
            else:
                q = bgm_query or data.get("bgm_query") or DEFAULT_BGM_QUERY
                data["bgm_credit"] = free_bgm(q, f)
                print("배경음악 받음(Mixkit, 무료): '%s' → %s (%.0f초) %s" % (q, f.name, _dur(f), data["bgm_credit"]["url"]))
        data["bgm"] = {"src": "audio/bgm.mp3", "volume": float(data.get("bgm", {}).get("volume", bgm_volume))}
    sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("scenes.json 갱신 완료")


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--bgm-prompt", default=None, help="(ElevenLabs) 배경음악 분위기 묘사")
    ap.add_argument("--bgm-query", default=None, help="(무료 Mixkit) 음악 검색어, 예: 'upbeat pop', 'epic cinematic'")
    ap.add_argument("--bgm-sec", type=int, default=180, help="배경음악 길이(초) — 영상 전체에 반복")
    ap.add_argument("--bgm-volume", type=float, default=0.10)
    ap.add_argument("--no-bgm", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--force-bgm", action="store_true", help="배경음악 다시 생성")
    a = ap.parse_args()
    run(Path(a.out_dir), bgm=not a.no_bgm, sfx=not a.no_sfx, bgm_prompt=a.bgm_prompt,
        force_bgm=a.force_bgm, bgm_sec=a.bgm_sec, bgm_volume=a.bgm_volume, bgm_query=a.bgm_query)


if __name__ == "__main__":
    _main()
