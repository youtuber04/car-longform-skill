#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""완성된 영상 프로젝트(props.json) → CapCut 편집용 드래프트.

CapCut 에서 열면 이렇게 보인다(국뽕영상ai자동화 — 레이어 분리):
  V1 실사 영상    : 장면별 컷 — 실사 푸티지(구간 트림·슬로모 속도). 모션 장면 자리엔 그 배경 실사.
                    줌은 키프레임으로 재현
  V2 모션그래픽   : 모션 장면의 카드 그래픽만(투명 배경 MOV, ProRes 4444) — 실사 위 레이어.
                    투명본(media/NN_overlay.mov)이 없는 장면은 V1 에 합성본(실사+카드) mp4 를 넣는다
  T1 카드        : 녹색 숫자/제목 카드(텍스트, 배경 박스)
  T2 자막        : 한 줄 자막(영상과 같은 분할·같은 타이밍)
  A1 TTS         : 장면별 나레이션 wav
  A2 현장음      : 내레이션을 멈추고 소스 원본 소리를 들려주는 구간(natural_sound.py)
  A3~ 배경음악·효과음
레이어 정보(배경 실사·투명본)는 OUT/scenes.json 에서 읽는다(props.json 에는 합성본만 있음).

CapCut 의 draft_content.json 은 평문 JSON(시간 단위 µs)이다. 필드가 많고 버전마다 늘어나므로
처음부터 쓰지 않고, 사용자 PC 의 기존 드래프트에서 같은 종류의 객체를 복제해 값만 바꾼다
(→ 설치된 CapCut 버전이 기대하는 필드가 그대로 유지된다).

CLI:
  python capcut_export.py <OUT_dir>                       # 드래프트 생성 + CapCut 목록 등록
  python capcut_export.py <OUT_dir> --name 내프로젝트 --template "1008-복사"
CapCut 이 켜져 있으면 목록 등록(root_meta_info.json)이 덮어써질 수 있어 먼저 종료를 요구한다.
"""

from __future__ import annotations

import argparse
import copy
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolpaths  # noqa: E402

SKILL_DIR = Path(__file__).resolve().parent.parent
PROPS = SKILL_DIR / "remotion" / "src" / "props.json"
LOCAL = Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut"
ROOT_META = LOCAL / "User Data" / "Projects" / "com.lveditor.draft" / "root_meta_info.json"
US = 1_000_000

# Remotion 컴포넌트(KenBurnsImage/FootageClip)와 같은 배율
ZOOM = {"kenburns_in": (1.0, 1.12), "kenburns_out": (1.12, 1.0),
        "zoom_in": (1.0, 1.08), "zoom_out": (1.08, 1.0), "pan_left": (1.1, 1.1), "pan_right": (1.1, 1.1)}

# CapCut 텍스트 크기(1080p 기준 대략 px ≈ size × 5)와 위치(transform: 화면 중앙 0, 위/오른쪽 +1)
# 자막: 사용자 지시(2026-10-23) — 글꼴 크기 7 고정, 가운데 정렬, X 0, Y -820(CapCut 화면 값).
# CapCut 화면의 위치 값 = transform × 캔버스 높이(1080) → Y -820 = -820/1080 (사용자 드래프트 '0720 (4)' 크기 7·y -0.73 로 확인)
SUB_SIZE, SUB_X, SUB_Y = 7.0, 0.0, -820 / 1080
SUB_YELLOW = (1.0, 0.886, 0.290)        # Remotion 자막 강조색 #ffe24a
CARD_POS = {"top-left": (-0.55, 0.62), "top-right": (0.55, 0.62), "top-center": (0.0, 0.62),
            "center": (0.0, 0.0), "bottom-left": (-0.55, -0.35), "bottom-right": (0.55, -0.35)}


def nid() -> str:
    u = str(uuid.uuid4()).upper()
    return u[:14] + u[14:19].lower() + u[19:]  # CapCut 은 4번째 묶음이 소문자(예: 4c1e)


def us(sec: float) -> int:
    return int(round(sec * US))


def probe(path: Path) -> dict:
    ff = toolpaths.ffprobe() or "ffprobe"
    out = subprocess.run([ff, "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                          "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8")
    j = json.loads(out.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    return {"duration": float(j.get("format", {}).get("duration") or 0), "width": v.get("width", 0),
            "height": v.get("height", 0), "has_audio": a}


# ---------------------------------------------------------------- 템플릿(원형 객체)
class Protos:
    """기존 드래프트에서 종류별 원형 객체를 찾아 둔다."""

    NEED = ("video", "photo", "audio", "text")

    def __init__(self, draft_dir: Path):
        self.dir = draft_dir
        self.d = json.loads((draft_dir / "draft_content.json").read_text(encoding="utf-8"))
        M = self.d["materials"]
        self.kind = {o["id"]: k for k, v in M.items() if isinstance(v, list)
                     for o in v if isinstance(o, dict) and "id" in o}
        self.byid = {o["id"]: o for k, v in M.items() if isinstance(v, list)
                     for o in v if isinstance(o, dict) and "id" in o}
        self.p = {}
        for t in self.d["tracks"]:
            for s in t["segments"]:
                m = self.byid.get(s["material_id"])
                if not m:
                    continue
                key = {"video": "video", "photo": "photo", "extract_music": "audio", "text": "text"}.get(m.get("type"))
                if key and key not in self.p:
                    self.p[key] = (s, m)
        if "photo" not in self.p and "video" in self.p:  # 사진은 영상 원형으로도 만들 수 있다
            for m in M.get("videos", []):
                if m.get("type") == "photo":
                    self.p["photo"] = (self.p["video"][0], m)
                    break
        self.track = {}
        for t in self.d["tracks"]:
            self.track.setdefault(t["type"], t)

    def ok(self) -> bool:
        return all(k in self.p for k in self.NEED)

    def clone(self, key: str, materials: dict):
        """세그먼트+소재+부속 소재(speeds 등)를 새 id 로 복제해 materials 에 넣고 (seg, mat) 반환."""
        s0, m0 = self.p[key]
        seg, mat = copy.deepcopy(s0), copy.deepcopy(m0)
        mat["id"] = nid()
        seg["id"] = nid()
        seg["material_id"] = mat["id"]
        refs = []
        for r in s0.get("extra_material_refs", []):
            k = self.kind.get(r)
            if not k:
                continue
            o = copy.deepcopy(self.byid[r])
            o["id"] = nid()
            if k == "speeds":
                o["speed"] = 1.0
                o["curve_speed"] = None
            materials.setdefault(k, []).append(o)
            refs.append(o["id"])
        seg["extra_material_refs"] = refs
        seg["common_keyframes"] = []
        seg["keyframe_refs"] = []
        seg["speed"] = 1.0
        seg["visible"] = True
        if seg.get("clip"):
            seg["clip"]["transform"] = {"x": 0.0, "y": 0.0}
            seg["clip"]["scale"] = {"x": 1.0, "y": 1.0}
            seg["clip"]["rotation"] = 0.0
            seg["clip"]["alpha"] = 1.0
        if "uniform_scale" in seg:
            seg["uniform_scale"] = {"on": True, "value": 1.0}
        return seg, mat


def pick_template(drafts_root: Path, name: str | None) -> Protos:
    if name:
        p = Protos(drafts_root / name)
        if not p.ok():
            sys.exit("템플릿 '%s' 에 영상·사진·오디오·텍스트가 모두 있지 않습니다: %s" % (name, sorted(p.p)))
        return p
    cands = sorted(glob.glob(str(drafts_root / "*" / "draft_content.json")), key=os.path.getmtime, reverse=True)
    for c in cands:
        try:
            p = Protos(Path(c).parent)
        except (ValueError, OSError, KeyError):
            continue  # 암호화됐거나 깨진 드래프트
        if p.ok():
            return p
    sys.exit("영상·사진·오디오·텍스트가 모두 들어간 CapCut 드래프트를 찾지 못했습니다. "
             "CapCut 에서 아무 영상·사진·음악·텍스트를 하나씩 넣은 프로젝트를 저장한 뒤 다시 실행하세요.")


# ---------------------------------------------------------------- 자막(Subtitles.tsx 와 같은 분할)
def chunk(toks, max_chars):
    total = sum(len(t["text"]) for t in toks) + max(0, len(toks) - 1)
    n = max(1, math.ceil(total / max_chars))
    target = min(max_chars, math.ceil(total / n) + 2)
    lines, cur, ln = [], [], 0
    for t in toks:
        add = (1 if cur else 0) + len(t["text"])
        if cur and ln + add > target:
            lines.append(cur)
            cur, ln = [], 0
        cur.append(t)
        ln += (1 if len(cur) > 1 else 0) + len(t["text"])
    if cur:
        lines.append(cur)
    return lines


SENT_END = re.compile(r"[.?!。…][\"'”’)\]]*$")


def scene_lines(sc, fps, max_chars=None):
    """[(tokens, start_s, end_s)] — 문장 단위 한 줄(Subtitles.tsx 와 같은 분할), 씬 기준 시간.
    tokens = [{text, start, end}] (단어 타이밍). 다음 문장 시작까지 유지(영상과 동일)."""
    dur = sc["dur"] / fps
    words = sc.get("words") or []
    if words:
        toks = [{"text": w["text"], "start": w["start"], "end": w["end"]} for w in words]
    else:
        parts = (sc.get("narration") or "").split()
        tot = sum(len(p) for p in parts) or 1
        acc, toks = 0, []
        for p in parts:
            s = acc / tot * dur
            acc += len(p)
            toks.append({"text": p, "start": s, "end": acc / tot * dur})
    if not toks:
        return []
    lines, cur = [], []
    for t in toks:
        cur.append(t)
        if SENT_END.search(t["text"]):
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    out = []
    for i, ln in enumerate(lines):
        st = 0.0 if i == 0 else ln[0]["start"]
        en = dur if i == len(lines) - 1 else lines[i + 1][0]["start"]
        if en - st > 0.05:
            out.append((ln, st, en))
    return out


def karaoke_segments(line, st, en, karaoke=True):
    """한 문장 → [(runs, s0, s1)]: 단어마다 그 단어만 노란색인 같은 문장(카라오케). 타이밍 없으면 흰색 한 개."""
    words = [t["text"] for t in line]
    white = (1.0, 1.0, 1.0)
    if not karaoke or len(line) == 1 and line[0]["end"] - line[0]["start"] <= 0:
        return [([(" ".join(words), SUB_SIZE, white, True)], st, en)]
    out = []
    for k, t in enumerate(line):
        s0 = st if k == 0 else t["start"]
        s1 = en if k == len(line) - 1 else line[k + 1]["start"]
        if s1 - s0 <= 0.02:
            continue
        runs = []
        before, after = " ".join(words[:k]), " ".join(words[k + 1:])
        if before:
            runs.append((before + " ", SUB_SIZE, white, True))
        runs.append((words[k], SUB_SIZE, SUB_YELLOW, True))
        if after:
            runs.append((" " + after, SUB_SIZE, white, True))
        out.append((runs, s0, s1))
    return out or [([(" ".join(words), SUB_SIZE, white, True)], st, en)]


# ---------------------------------------------------------------- 텍스트 소재
def text_content(runs):
    """runs = [(text, size, rgb(0~1), stroke_bool)] → CapCut content JSON(문자열)."""
    full, styles, pos = "", [], 0
    for txt, size, rgb, stroke in runs:
        n = len(txt.encode("utf-16-le")) // 2
        st = {"fill": {"content": {"render_type": "solid", "solid": {"color": list(rgb)}}},
              "font": {"path": "", "id": ""}, "size": size, "bold": True, "useLetterColor": True,
              "range": [pos, pos + n]}
        if stroke:
            st["strokes"] = [{"content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": [0, 0, 0]}},
                              "width": 0.08}]
        styles.append(st)
        full += txt
        pos += n
    return full, styles


def make_text(P: Protos, materials, runs, start_s, dur_s, x, y, render_index, track_index,
              stroke=True, bg=None, align=1):
    seg, mat = P.clone("text", materials)
    full, styles = text_content(runs)
    font_path = mat.get("font_path", "")
    for st in styles:
        st["font"]["path"] = font_path
    mat["content"] = json.dumps({"text": full, "styles": styles}, ensure_ascii=False)
    mat["font_size"] = float(runs[0][1])
    mat["text_size"] = int(runs[0][1] * 2)
    mat["text_color"] = "#FFFFFF"
    mat["alignment"] = align
    mat["line_max_width"] = 0.9
    mat["has_shadow"] = True
    mat["shadow_color"] = "#000000"
    mat["shadow_alpha"] = 0.85
    flag = 7
    if stroke:
        mat["border_color"] = "#000000"
        mat["border_width"] = 0.08
        mat["border_alpha"] = 1.0
        flag |= 8
    else:
        mat["border_color"] = ""
    if bg:
        mat["background_style"] = 1
        mat["background_color"] = bg[0]
        mat["background_alpha"] = bg[1]
        mat["background_round_radius"] = 0.3
        mat["background_width"] = 0.16
        mat["background_height"] = 0.16
        flag |= 16
    flag |= 32  # shadow
    mat["check_flag"] = flag
    seg["source_timerange"] = None
    seg["target_timerange"] = {"start": us(start_s), "duration": max(1, us(dur_s))}
    seg["clip"]["transform"] = {"x": x, "y": y}
    seg["render_index"] = render_index
    seg["track_render_index"] = track_index
    materials.setdefault("texts", []).append(mat)
    return seg


def zoom_keyframes(a, b, dur_us):
    if abs(a - 1.0) < 1e-6 and abs(b - 1.0) < 1e-6:
        return []
    out = []
    for prop in ("KFTypeScaleX", "KFTypeScaleY"):
        kl = []
        for off, val in ((0, a), (max(1, dur_us - 1), b)):
            kl.append({"id": nid(), "curveType": "Line", "time_offset": off,
                       "left_control": {"x": 0.0, "y": 0.0}, "right_control": {"x": 0.0, "y": 0.0},
                       "values": [val], "string_value": "", "graphID": ""})
        out.append({"id": nid(), "material_id": "", "property_type": prop, "keyframe_list": kl})
    return out


# ---------------------------------------------------------------- 본체
def build(out: Path, props: dict, P: Protos, draft_dir: Path, name: str):
    fps = props.get("fps", 30)
    W, H = props.get("width", 1920), props.get("height", 1080)
    max_chars = int(props.get("subtitleMaxChars", 22))
    total_us = us(props["durationInFrames"] / fps)

    d = copy.deepcopy(P.d)
    tl_id = nid()
    d["id"] = tl_id
    d["name"] = ""
    d["duration"] = total_us
    d["fps"] = float(fps)
    d["canvas_config"] = {**d.get("canvas_config", {}), "width": W, "height": H, "ratio": "original"}
    d["create_time"] = d["update_time"] = int(time.time())
    for k, v in list(d["materials"].items()):
        if isinstance(v, list):
            d["materials"][k] = []
    d["keyframes"] = {k: [] for k in (d.get("keyframes") or {})}
    d["relationships"] = []
    d["group_container"] = None
    d["time_marks"] = None
    mats = d["materials"]

    def track(kind, tname, flag=0, attr=0):
        t = copy.deepcopy(P.track[kind])
        t.update({"id": nid(), "type": kind, "flag": flag, "attribute": attr, "name": tname,
                  "is_default_name": False, "segments": []})
        return t

    v1 = track("video", "실사 영상")
    v2 = track("video", "모션그래픽", flag=2)   # 위에 겹치는 영상 트랙은 flag 2 (사용자 드래프트에서 확인)
    t_card = track("text", "카드")
    t_sub = track("text", "자막")
    a1 = track("audio", "TTS 나레이션", attr=P.track["audio"].get("attribute", 0))
    a_nat = track("audio", "현장음", attr=P.track["audio"].get("attribute", 0))
    # 레이어 정보: 모션 장면의 배경 실사(bg, bg_start)·투명본(overlay) — scenes.json 에만 있다
    smap = {}
    sj = out / "scenes.json"
    if sj.is_file():
        smap = {s["id"]: (s.get("media") or {}) for s in json.loads(sj.read_text(encoding="utf-8")).get("scenes", [])}
    meta_media = []
    vid_cache: dict[str, dict] = {}
    aud_cache: dict[str, dict] = {}
    missing = []

    def video_material(rel: str, is_photo: bool):
        if rel in vid_cache:
            return vid_cache[rel]
        f = (out / rel).resolve()
        if not f.is_file():
            missing.append(rel)
            return None
        info = probe(f)
        _, mat = P.clone("photo" if is_photo else "video", {})  # 부속 소재는 세그먼트마다 따로
        mat.update({"path": f.as_posix(), "material_name": f.name, "width": info["width"],
                    "height": info["height"], "has_audio": info["has_audio"],
                    "duration": 10800 * US if is_photo else us(info["duration"]),
                    "type": "photo" if is_photo else "video",
                    "unique_id": hashlib.md5(f.as_posix().encode("utf-8")).hexdigest(),
                    "local_material_id": str(uuid.uuid4())})
        for k in ("media_path", "reverse_path", "intensifies_path", "cartoon_path"):
            if k in mat:
                mat[k] = ""
        mats.setdefault("videos", []).append(mat)
        meta_media.append((f, mat["duration"], info, "photo" if is_photo else "video"))
        vid_cache[rel] = mat
        return mat

    def put_video(trk, rel, src_start_s, speed, ridx, tidx, st_us, du_us, motion="none", is_photo=False):
        vm = video_material(rel, is_photo)
        if not vm:
            return
        seg, _ = P.clone("photo" if is_photo else "video", mats)
        seg["material_id"] = vm["id"]
        if is_photo:
            speed, src_us, src_du = 1.0, 0, du_us
        else:
            src_du = int(round(du_us * speed))         # 원본 길이 = 타임라인 길이 × 속도
            if src_du > vm["duration"]:                 # 그래도 모자라면 속도를 더 낮춰 끝까지 채운다
                src_du = vm["duration"]
                speed = max(0.1, src_du / du_us)
            src_us = us(src_start_s)
            if src_us + src_du > vm["duration"]:
                src_us = max(0, vm["duration"] - src_du)
        seg["source_timerange"] = {"start": src_us, "duration": src_du}
        seg["target_timerange"] = {"start": st_us, "duration": du_us}
        seg["speed"] = round(speed, 4)
        if abs(speed - 1.0) > 1e-4:                     # 속도 소재(speeds)도 같은 값 — 1008-복사 드래프트 구조
            ids = set(seg.get("extra_material_refs", []))
            for o in mats.get("speeds", []):
                if o["id"] in ids:
                    o["speed"] = round(speed, 4)
                    o["mode"] = 0
        seg["volume"] = 0.0  # 오디오는 TTS 만
        seg["last_nonzero_volume"] = 1.0
        seg["render_index"] = ridx
        seg["track_render_index"] = tidx
        a, b = ZOOM.get(motion or "none", (1.0, 1.0))
        seg["common_keyframes"] = zoom_keyframes(a, b, du_us)
        if a == b and a != 1.0:
            seg["clip"]["scale"] = {"x": a, "y": a}
        trk["segments"].append(seg)

    def add_audio(trk, rel, st_us, max_us, volume, tidx):
        """오디오 소재(TTS·배경음악·효과음) 세그먼트 하나. 실제로 쓴 길이(µs) 반환."""
        f = (out / rel).resolve()
        if not f.is_file():
            missing.append(rel)
            return 0
        if rel not in aud_cache:
            info = probe(f)
            _, am = P.clone("audio", {})
            am.update({"path": f.as_posix(), "name": f.name, "duration": us(info["duration"]),
                       "unique_id": hashlib.md5(f.as_posix().encode("utf-8")).hexdigest(),
                       "music_id": str(uuid.uuid4()), "local_material_id": str(uuid.uuid4()),
                       "wave_points": []})
            mats.setdefault("audios", []).append(am)
            meta_media.append((f, am["duration"], info, "music"))
            aud_cache[rel] = am
        am = aud_cache[rel]
        seg, _ = P.clone("audio", mats)
        seg["material_id"] = am["id"]
        ad = min(max_us, am["duration"])
        seg["source_timerange"] = {"start": 0, "duration": ad}
        seg["target_timerange"] = {"start": st_us, "duration": ad}
        seg["volume"] = volume
        seg["last_nonzero_volume"] = volume
        seg["clip"] = None
        seg["render_index"] = 0
        seg["track_render_index"] = tidx
        trk["segments"].append(seg)
        return ad

    sfx_events = []
    long_lines = []
    for i, sc in enumerate(props["scenes"]):
        st_us, du_us = us(sc["start"] / fps), us(sc["dur"] / fps)
        m = sc.get("media") or {}
        sm = smap.get(sc.get("id"), {})
        is_photo = m.get("type") in ("ai_image", "image", "photo")
        layered = (m.get("type") == "motion" and sm.get("overlay") and sm.get("bg")
                   and (out / sm["overlay"]).is_file() and (out / sm["bg"]).is_file())
        if layered:
            # V1 = 그 장면의 배경 실사, V2 = 투명 카드 그래픽 → CapCut 에서 따로 고칠 수 있다
            put_video(v1, sm["bg"], float(sm.get("bg_start", 0)), 1.0, 0, 0, st_us, du_us)
            put_video(v2, sm["overlay"], 0.0, 1.0, 1, 1, st_us, du_us)
        elif m.get("src"):
            motion = "none" if m.get("type") == "motion" else m.get("motion")
            put_video(v1, m["src"], 0 if is_photo else (m.get("startFrom") or 0) / fps,
                      float(m.get("rate") or 1.0), 0, 0, st_us, du_us, motion, is_photo)

        # TTS
        if sc.get("audio"):
            add_audio(a1, sc["audio"], st_us, du_us, 1.0, 4)
        # 효과음(audio_fx.py 배치) — 나중에 겹치지 않게 트랙을 나눠 담는다
        for s in sc.get("sfx") or []:
            if s.get("name") == "natsound":
                # 현장음(소스 원본 소리)은 효과음과 섞지 않고 '현장음' 트랙 하나에 모은다 — 사용자가 따로 키우거나 줄이기 쉽게
                add_audio(a_nat, s["src"], st_us + us(float(s.get("at", 0))), du_us, float(s.get("volume", 0.7)), 5)
                continue
            sfx_events.append((st_us + us(float(s.get("at", 0))), s["src"], float(s.get("volume", 0.35)),
                               st_us + du_us))

        # 자막(한 줄)
        if props.get("subtitles", True):
            # 문장 단위 한 줄 + 카라오케(읽는 단어만 노란색) — 단어가 바뀔 때마다 같은 문장 조각을 이어 붙인다
            for line, l0, l1 in scene_lines(sc, fps):
                _txt = " ".join(x["text"] for x in line)
                if len(_txt) > 45:
                    long_lines.append((sc.get("id"), len(_txt), _txt[:30]))
                for runs, s0, s1 in karaoke_segments(line, l0, l1, karaoke=bool(sc.get("words"))):
                    seg = make_text(P, mats, runs, sc["start"] / fps + s0, s1 - s0, SUB_X, SUB_Y, 14001, 3)
                    mats["texts"][-1]["line_max_width"] = 0.98   # 한 줄 유지(줄바꿈 방지)
                    t_sub["segments"].append(seg)
        # 카드
        for c in sc.get("cards") or []:
            at = float(c.get("at", 0))
            cs = sc["start"] / fps + at
            cd = max(0.5, sc["dur"] / fps - at)
            x, y = CARD_POS.get(c.get("pos", "top-left"), CARD_POS["top-left"])
            acc = c.get("accent", "#ff9b2f").lstrip("#")
            acc_rgb = tuple(int(acc[k:k + 2], 16) / 255 for k in (0, 2, 4))
            light = (0.918, 0.953, 0.933)
            if c.get("type") == "stat":
                runs = []
                if c.get("label"):
                    runs.append((c["label"] + "\n", 9.0, light, False))
                if c.get("value"):
                    runs.append((c["value"] + ("\n" if c.get("sub") else ""), 26.0, acc_rgb, False))
                if c.get("sub"):
                    runs.append((c["sub"], 9.0, light, False))
                al = 0
            else:
                runs = [(c.get("text") or c.get("value") or "", 22.0, (1, 1, 1), False)]
                al = 1
            if runs:
                t_card["segments"].append(make_text(P, mats, runs, cs, cd, x, y, 14002, 2,
                                                    stroke=False, bg=("#223D2D", 0.88), align=al))

    # 배경음악: 영상 길이만큼 이어 붙여 반복(내레이션보다 작게)
    a_bgm = track("audio", "배경음악", attr=P.track["audio"].get("attribute", 0))
    bgm = props.get("bgm") or {}
    if bgm.get("src"):
        t = 0
        while t < total_us - US // 10:
            used = add_audio(a_bgm, bgm["src"], t, total_us - t, float(bgm.get("volume", 0.1)), 5)
            if not used:
                break
            t += used
    # 효과음: 겹치면 다음 트랙으로(최대 4개)
    sfx_tracks = []
    for start, rel, vol, scene_end in sorted(sfx_events):
        trk = next((tr for tr, end in sfx_tracks if end <= start), None)
        if trk is None:
            if len(sfx_tracks) >= 4:
                continue
            trk = track("audio", "효과음 %d" % (len(sfx_tracks) + 1), attr=P.track["audio"].get("attribute", 0))
            sfx_tracks.append([trk, 0])
        used = add_audio(trk, rel, start, max(US // 10, total_us - start), vol, 6 + [x[0] for x in sfx_tracks].index(trk))
        for x in sfx_tracks:
            if x[0] is trk:
                x[1] = start + (used or 0)

    if long_lines:
        print("⚠ 45자 넘는 자막 문장 %d개 — CapCut(크기 7)에서 두 줄로 넘어갈 수 있음:" % len(long_lines))
        for sid, n, head in long_lines[:12]:
            print("   씬 %s (%d자) %s…" % (sid, n, head))
    d["tracks"] = [t for t in (v1, v2, t_card, t_sub, a1, a_nat, a_bgm, *[x[0] for x in sfx_tracks]) if t["segments"]]
    return d, tl_id, meta_media, missing


def write_draft(d, tl_id, meta_media, P: Protos, draft_dir: Path, name: str, cover_src: Path | None):
    if draft_dir.exists():
        bak = draft_dir.with_name(draft_dir.name + "_old_%s" % time.strftime("%H%M%S"))
        draft_dir.rename(bak)
        print("기존 같은 이름 드래프트 →", bak.name)
    (draft_dir / "Timelines" / tl_id).mkdir(parents=True)
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    for p in (draft_dir, draft_dir / "Timelines" / tl_id):
        for fn in ("draft_content.json", "draft_content.json.bak", "template-2.tmp"):
            (p / fn).write_text(body, encoding="utf-8")

    now_us = int(time.time() * US)
    proj = {"config": {"color_space": -1, "hdr_vivid": False, "mixed_track_mode_on": False,
                       "render_index_track_mode_on": False, "use_float_render": False},
            "create_time": now_us, "id": nid(), "main_timeline_id": tl_id,
            "timelines": [{"create_time": now_us, "id": tl_id, "is_marked_delete": False,
                           "name": "타임라인 01", "update_time": now_us}], "update_time": now_us, "version": 0}
    (draft_dir / "Timelines" / "project.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    (draft_dir / "timeline_layout.json").write_text(json.dumps(
        {"dockItems": [{"dockIndex": 0, "ratio": 1, "timelineIds": [tl_id], "timelineNames": ["타임라인 01"]}],
         "layoutOrientation": 1}, ensure_ascii=False), encoding="utf-8")
    t = int(time.time())
    (draft_dir / "draft_settings").write_text(
        "[General]\ndraft_create_time=%d\ndraft_last_edit_time=%d\nreal_edit_seconds=0\nreal_edit_keys=0\n" % (t, t),
        encoding="utf-8")
    # 부작용 없는 설정 파일은 템플릿에서 그대로
    for fn in ("draft_agency_config.json", "draft_biz_config.json", "attachment_pc_common.json",
               "performance_opt_info.json", "common_attachment/attachment_pc_timeline.json"):
        src = P.dir / fn
        if src.is_file():
            (draft_dir / fn).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, draft_dir / fn)
    for fn in ("attachment_pc_common.json",):
        src = P.dir / fn
        if src.is_file():
            shutil.copy2(src, draft_dir / "Timelines" / tl_id / fn)

    # 표지
    if cover_src and cover_src.is_file():
        ff = toolpaths.ffmpeg() or "ffmpeg"
        subprocess.run([ff, "-y", "-v", "error", "-ss", "3", "-i", str(cover_src), "-frames:v", "1",
                        "-vf", "scale=640:-2", str(draft_dir / "draft_cover.jpg")])
        if (draft_dir / "draft_cover.jpg").is_file():
            shutil.copy2(draft_dir / "draft_cover.jpg", draft_dir / "Timelines" / tl_id / "draft_cover.jpg")

    # 미디어 패널 목록 + 메타
    items = []
    for f, dur, info, mt in meta_media:
        items.append({"ai_group_type": "", "create_time": t, "duration": dur, "enter_from": 0,
                      "extra_info": f.name, "file_Path": f.as_posix(), "height": info["height"],
                      "id": str(uuid.uuid4()), "import_time": t, "import_time_ms": now_us, "item_source": 1,
                      "material_color_tag": "", "md5": "", "metetype": mt,
                      "roughcut_time_range": {"duration": dur, "start": 0},
                      "sub_time_range": {"duration": -1, "start": -1}, "type": 0, "width": info["width"]})
    (draft_dir / "draft_virtual_store.json").write_text(json.dumps(
        {"draft_materials": [], "draft_virtual_store": [
            {"type": 0, "value": [{"creation_time": 0, "display_name": "", "filter_type": 0, "id": "",
                                   "import_time": 0, "import_time_us": 0, "material_color_tag": "",
                                   "sort_sub_type": 0, "sort_type": 0, "subdraft_filter_type": 0}]},
            {"type": 1, "value": [{"child_id": it["id"], "parent_id": ""} for it in items]},
            {"type": 2, "value": []}]}, ensure_ascii=False), encoding="utf-8")

    mi = json.loads((P.dir / "draft_meta_info.json").read_text(encoding="utf-8"))
    draft_id = nid()
    root = draft_dir.parent
    mi.update({"draft_id": draft_id, "draft_name": name, "draft_fold_path": draft_dir.as_posix(),
               "draft_root_path": str(root), "draft_cover": "draft_cover.jpg",
               "draft_materials": [{"type": 0, "value": items}] + [{"type": k, "value": []} for k in (1, 2, 3, 6, 7, 8)],
               "draft_materials_copied_info": [], "draft_segment_extra_info": [],
               "tm_draft_create": now_us, "tm_draft_modified": now_us, "tm_duration": d["duration"],
               "draft_timeline_materials_size_": sum(f.stat().st_size for f, *_ in meta_media)})
    (draft_dir / "draft_meta_info.json").write_text(json.dumps(mi, ensure_ascii=False), encoding="utf-8")
    return draft_id, now_us


def register(draft_dir: Path, name: str, draft_id: str, now_us: int, duration: int, size: int):
    if not ROOT_META.is_file():
        print("CapCut 목록 파일이 없어 등록은 건너뜀(CapCut 을 열면 폴더를 스캔해 보일 수 있음).")
        return
    r = json.loads(ROOT_META.read_text(encoding="utf-8"))
    shutil.copy2(ROOT_META, ROOT_META.with_suffix(".json.bak_capcut_export"))
    fold = draft_dir.as_posix()
    r["all_draft_store"] = [e for e in r["all_draft_store"] if e.get("draft_fold_path") != fold]
    tmpl = copy.deepcopy(r["all_draft_store"][0]) if r["all_draft_store"] else {}
    tmpl.update({"draft_cover": fold + "\\draft_cover.jpg", "draft_fold_path": fold, "draft_id": draft_id,
                 "draft_json_file": fold + "\\draft_content.json", "draft_name": name,
                 "draft_root_path": draft_dir.parent.as_posix(), "draft_timeline_materials_size": size,
                 "tm_draft_create": now_us, "tm_draft_modified": now_us, "tm_draft_removed": 0,
                 "tm_duration": duration, "cloud_draft_sync": False, "draft_is_invisible": False})
    r["all_draft_store"].insert(0, tmpl)
    if isinstance(r.get("draft_ids"), int):
        r["draft_ids"] += 1
    ROOT_META.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")


def capcut_running() -> bool:
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CapCut.exe"], capture_output=True)
        return b"CapCut.exe" in (out.stdout or b"")
    except OSError:
        return False


def default_drafts_root() -> Path | None:
    if ROOT_META.is_file():
        r = json.loads(ROOT_META.read_text(encoding="utf-8"))
        roots = [e.get("draft_root_path") for e in r.get("all_draft_store", []) if e.get("draft_root_path")]
        if roots:
            return Path(max(set(roots), key=roots.count))
    return None


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--props", default=str(PROPS))
    ap.add_argument("--name", default=None, help="CapCut 프로젝트 이름(기본: <OUT 폴더명>_편집용)")
    ap.add_argument("--drafts-root", default=None)
    ap.add_argument("--template", default=None, help="원형으로 쓸 기존 드래프트 폴더명")
    ap.add_argument("--no-register", action="store_true")
    a = ap.parse_args()

    out = Path(a.out_dir)
    props = json.loads(Path(a.props).read_text(encoding="utf-8"))
    sc = out / "scenes.json"
    if sc.is_file():
        title = json.loads(sc.read_text(encoding="utf-8")).get("title", "")
        if title and props.get("title") and title != props["title"]:
            sys.exit("props.json(%s) 이 이 OUT(%s) 의 것이 아닙니다 — build_props.py 를 먼저 실행하세요."
                     % (props["title"], title))
    if capcut_running() and not a.no_register:
        sys.exit("CapCut 이 실행 중입니다. CapCut 을 완전히 종료한 뒤 다시 실행하세요(목록 등록이 덮어써짐).")
    root = Path(a.drafts_root) if a.drafts_root else default_drafts_root()
    if not root or not root.is_dir():
        sys.exit("CapCut 드래프트 폴더를 찾지 못했습니다. --drafts-root 로 지정하세요.")
    P = pick_template(root, a.template)
    name = a.name or (out.name.split("_", 1)[-1] + "_편집용")
    draft_dir = root / name
    print("템플릿:", P.dir.name, "→ 새 드래프트:", draft_dir)

    d, tl_id, meta_media, missing = build(out, props, P, draft_dir, name)
    if missing:
        print("⚠ 없는 파일 %d개(건너뜀): %s" % (len(missing), ", ".join(sorted(set(missing))[:10])))
    cover = next(iter(sorted(out.glob("*.mp4"), key=lambda p: p.stat().st_size, reverse=True)), None)
    draft_id, now_us = write_draft(d, tl_id, meta_media, P, draft_dir, name, cover)
    if not a.no_register:
        register(draft_dir, name, draft_id, now_us, d["duration"], sum(f.stat().st_size for f, *_ in meta_media))
    cnt = {t["name"]: len(t["segments"]) for t in d["tracks"]}
    print("완료: %s (%.1f초) 트랙 %s" % (name, d["duration"] / US, cnt))


if __name__ == "__main__":
    _main()
