#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""영상 완성 후 자동으로 CapCut 편집용 프로젝트 만들기(PHASE 6 — 묻지 않고 항상 실행).

사용자가 CapCut 에서 컷편집·자막·오디오를 직접 고칠 수 있게, 최종 렌더가 끝나면 이 스크립트 하나로:
  1) 모션 장면 투명본(media/NN_overlay.mov, 카드만) 이 없으면 motion_scenes.py --overlay-only 로 만든다
     (디스크가 모자라면 건너뛰고 그 장면은 합성본 mp4 로 들어간다 — 경고 출력)
  2) 이 영상 전용 props(OUT/_props_capcut.json)를 만든다 — 공유 remotion/ 폴더(다른 세션이 쓰는 중일 수 있음)는 건드리지 않음
  3) CapCut 이 켜져 있으면 꺼질 때까지 기다린다(기본 최대 30분, 30초마다 확인)
  4) capcut_export.py 로 레이어 분리 드래프트 생성 + CapCut 목록 등록
     V1 실사 컷 / V2 모션그래픽(투명) / T1 카드 / T2 한 줄 자막 / A1 TTS / A2 현장음 / 배경음악 / 효과음 1~4

CLI:
  python make_capcut.py <OUT_dir>                     # 이름 = <scenes.json title>_편집용
  python make_capcut.py <OUT_dir> --name 내프로젝트 --wait-min 60 --no-overlay
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

GB_PER_MOTION_MIN = 1.5      # ProRes 4444 투명본 실측(모션 5분 ≈ 7GB)


def _motion_ids_missing_overlay(out: Path, data: dict):
    miss, secs = [], 0.0
    for sc in data.get("scenes", []):
        m = sc.get("media") or {}
        if m.get("type") != "motion":
            continue
        ov = m.get("overlay")
        if ov and (out / ov).is_file():
            continue
        miss.append(sc["id"])
        a = out / (sc.get("audio") or "")
        secs += _dur(a) if sc.get("audio") and a.is_file() else float(sc.get("dur_sec", 5))
    return miss, secs


def _dur(p: Path) -> float:
    import toolpaths
    r = subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def make_overlays(out: Path):
    data = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    miss, secs = _motion_ids_missing_overlay(out, data)
    if not miss:
        print("[1/4] 모션 투명본: 이미 모두 있음")
        return
    need = secs / 60 * GB_PER_MOTION_MIN + 5
    free = shutil.disk_usage(out).free / 1e9
    print("[1/4] 모션 투명본 %d장면(%.0f초) 만들기 — 필요 약 %.0fGB / 여유 %.0fGB" % (len(miss), secs, need, free))
    if free < need:
        print("  ⚠ 디스크 여유가 모자라 투명본을 건너뜀 → 그 장면은 CapCut V1 에 합성본(실사+카드)으로 들어갑니다")
        return
    r = subprocess.run([sys.executable, str(HERE / "motion_scenes.py"), str(out), "--overlay-only",
                        "--only", ",".join(str(i) for i in miss)])
    if r.returncode != 0:
        print("  ⚠ 투명본 렌더 일부 실패(그 장면은 합성본으로 들어감)")


def make_props(out: Path) -> Path:
    import build_props as B
    B.PUBLIC = out                                  # 길이·파일을 이 OUT 에서 읽음(공유 remotion/public 사용 안 함)
    B.PROPS_OUT = out / "_props_capcut.json"

    def _keep(src_str, out_dir, subdir):
        if not src_str:
            return None
        p = Path(src_str)
        return (src_str if not p.is_absolute() else "%s/%s" % (subdir, p.name)).replace("\\", "/")

    B._copy_into_public = _keep
    print("[2/4] CapCut 전용 props 만들기 →", B.PROPS_OUT.name)
    B.build(out)
    return B.PROPS_OUT


def wait_capcut_closed(wait_min: float) -> bool:
    from capcut_export import capcut_running
    t0 = time.time()
    warned = False
    while capcut_running():
        if not warned:
            print("[3/4] CapCut 이 실행 중 — 종료될 때까지 기다립니다(최대 %.0f분). CapCut 을 닫아 주세요." % wait_min)
            warned = True
        if time.time() - t0 > wait_min * 60:
            return False
        time.sleep(30)
    print("[3/4] CapCut 종료 확인")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--name", default=None)
    ap.add_argument("--template", default=None, help="원형 드래프트 폴더명(기본: 가장 최근 드래프트 자동 선택)")
    ap.add_argument("--wait-min", type=float, default=30)
    ap.add_argument("--no-overlay", action="store_true", help="투명본 없이(모션 장면은 합성본)")
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    data = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    name = a.name or (re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|—]+', " ", data.get("title") or out.name)).strip() + "_편집용")

    if not a.no_overlay:
        make_overlays(out)
    props = make_props(out)
    if not wait_capcut_closed(a.wait_min):
        sys.exit("CapCut 이 계속 켜져 있어 중단했습니다. CapCut 을 닫고 `python make_capcut.py \"%s\"` 를 다시 실행하세요." % out)
    print("[4/4] CapCut 드래프트 만들기:", name)
    cmd = [sys.executable, str(HERE / "capcut_export.py"), str(out), "--props", str(props), "--name", name]
    if a.template:
        cmd += ["--template", a.template]
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
