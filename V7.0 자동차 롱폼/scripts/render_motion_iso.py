# -*- coding: utf-8 -*-
"""모션그래픽 격리 병렬 렌더 (팡피디 V2.3, 2026-10-26 사용자 지시로 스킬에 저장).

왜 필요한가: motion_scenes.py 는 씬마다 OUT/motion/index.html 하나를 바꿔 쓰고 렌더한다.
같은 OUT 에 wb_motion.py 를 여러 개 동시에 돌리면 워커끼리 index.html 을 덮어써서
씬이 '다른 씬의 화면'으로 렌더된다(BMW 3시리즈 영상: 191씬 중 93씬이 PART 1 챕터 카드 등으로 잘못 나옴).

해결: 워커마다 OUT/_w/wN 폴더를 만들고
  - scenes.json 은 사본(워커가 자기 사본만 고친다)
  - motion/ 은 워커 자기 프로젝트(ensure_project 가 새로 만든다) → index.html 경합 없음
  - audio/ footage/ media/ (+ stills, 캡처, 썸네일 등 있으면) 은 OUT 원본으로 정션(mklink /J) 공유
    → 결과 media/NN_motion.mp4 는 OUT/media 에 바로 쌓인다(파일 이름이 씬마다 달라 충돌 없음)
  - 렌더 브라우저는 Remotion headless-shell 만(V2.3), TEMP 도 워커별로 분리.
끝나면 dup 검사: 모든 모션 mp4 의 같은 시점 프레임 지문을 비교해 '서로 다른 씬인데 똑같은 화면'을 찾는다.

사용:
  python render_motion_iso.py "OUT" [--workers 5] [--only 3,5,9] [--check-only]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

SK = Path(__file__).resolve().parent
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
SKILL = SK.parent
HS = SKILL / "remotion/node_modules/.remotion/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe"
SHARE = ["audio", "footage", "media", "stills", "캡처", "썸네일", "natsound", "source", "blender"]
sys.path.insert(0, str(SK))
try:
    from toolpaths import ffmpeg as _ff  # type: ignore
    FF = _ff() or str(Path.home() / "ffmpeg/bin/ffmpeg.exe")
except Exception:
    FF = shutil.which("ffmpeg") or str(Path.home() / "ffmpeg/bin/ffmpeg.exe")


def junction(link: Path, target: Path):
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    else:
        link.symlink_to(target, target_is_directory=True)


def unlink_dir(p: Path):
    """정션은 안의 원본을 지우지 않도록 링크만 제거."""
    if not p.exists() and not p.is_symlink():
        return
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "rmdir", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        p.unlink()


def motion_ids(out: Path, only: str | None):
    d = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in d["scenes"] if (s.get("media") or {}).get("type") == "motion"]
    if only:
        want = {int(x) for x in only.split(",") if x.strip()}
        ids = [i for i in ids if i in want]
    return ids


def render(out: Path, workers: int, only: str | None):
    if not HS.is_file():
        sys.exit("headless-shell 없음: %s  (cd remotion && npx remotion browser ensure)" % HS)
    ids = motion_ids(out, only)
    workers = max(1, min(workers, len(ids)))
    # media 가 없으면 정션이 안 걸려 워커 결과가 _w 안에 쌓였다가 정리 때 지워진다(2026-10-27 iX4: 7씬 렌더 0개)
    (out / "media").mkdir(exist_ok=True)
    wroot = out / "_w"
    if wroot.exists():
        for wd in [q for q in wroot.glob("w*") if q.is_dir()]:
            for sub in SHARE:
                unlink_dir(wd / sub)
        shutil.rmtree(wroot, ignore_errors=True)
    wroot.mkdir()
    procs = []
    for i in range(workers):
        grp = ids[i::workers]
        wd = wroot / ("w%d" % i)
        wd.mkdir()
        shutil.copy2(out / "scenes.json", wd / "scenes.json")
        for sub in SHARE:
            if (out / sub).is_dir():
                junction(wd / sub, out / sub)
        tmp = Path(os.environ.get("TEMP", str(out))) / ("wbiso_%d" % i)
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, TMP=str(tmp), TEMP=str(tmp), HYPERFRAMES_BROWSER_PATH=str(HS))
        log = open(wroot / ("w%d.log" % i), "w", encoding="utf-8")
        p = subprocess.Popen([sys.executable, str(SK / "wb_motion.py"), str(wd), "--only",
                              ",".join(map(str, grp)), "--force"], env=env, stdout=log, stderr=subprocess.STDOUT)
        procs.append((p, log, len(grp)))
        print("워커 %d: %d씬" % (i, len(grp)), flush=True)
        time.sleep(2)
    t0 = time.time()
    while any(p.poll() is None for p, _, _ in procs):
        time.sleep(30)
        n = sum(1 for i in ids if (out / "media" / ("%02d_motion.mp4" % i)).is_file()
                and (out / "media" / ("%02d_motion.mp4" % i)).stat().st_mtime > t0)
        print("  진행 %d/%d (%.0f분)" % (n, len(ids), (time.time() - t0) / 60), flush=True)
    for p, log, _ in procs:
        log.close()
    # 워커 사본에서 media.src 등 결과 필드를 OUT/scenes.json 에 반영(모션 씬만)
    main = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    byid = {s["id"]: s for s in main["scenes"]}
    for wd in sorted(q for q in wroot.glob("w*") if q.is_dir()):
        d = json.loads((wd / "scenes.json").read_text(encoding="utf-8"))
        for s in d["scenes"]:
            if s["id"] in ids and (s.get("media") or {}).get("type") == "motion":
                byid[s["id"]]["media"]["src"] = s["media"].get("src") or "media/%02d_motion.mp4" % s["id"]
                byid[s["id"]]["media"]["motion"] = s["media"].get("motion", "none")
    (out / "scenes.json").write_text(json.dumps(main, ensure_ascii=False, indent=2), encoding="utf-8")
    for wd in [q for q in wroot.glob("w*") if q.is_dir()]:
        for sub in SHARE:
            unlink_dir(wd / sub)
    shutil.rmtree(wroot, ignore_errors=True)
    print("렌더 끝 (%.0f분)" % ((time.time() - t0) / 60))


def dup_check(out: Path) -> int:
    """서로 다른 모션 씬인데 같은 화면(프레임 지문 동일)인 것을 찾는다. 0 이면 통과."""
    d = json.loads((out / "scenes.json").read_text(encoding="utf-8"))
    groups = collections.defaultdict(list)
    for s in d["scenes"]:
        m = s.get("media") or {}
        if m.get("type") != "motion":
            continue
        f = out / (m.get("src") or "media/%02d_motion.mp4" % s["id"])
        if not f.is_file():
            print("  [없음] %s" % f.name)
            continue
        key = b""
        for ts in ("1.2", "2.5"):
            r = subprocess.run([FF, "-v", "error", "-ss", ts, "-i", str(f), "-frames:v", "1",
                                "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"], capture_output=True)
            key += r.stdout
        groups[key].append(s["id"])
    dups = [g for g in groups.values() if len(g) > 1]
    bad = sum(len(g) - 1 for g in dups)
    if dups:
        print("[X] 같은 화면으로 렌더된 씬 그룹 %d개(중복 %d씬):" % (len(dups), bad))
        for g in dups:
            print("   ", g)
        print("  → 해당 씬들을 render_motion_iso.py --only ... 로 다시 렌더")
    else:
        print("[OK] 모션 화면 중복 없음 (%d씬)" % sum(len(g) for g in groups.values()))
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--only", default=None)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if not a.check_only:
        render(out, a.workers, a.only)
    sys.exit(1 if dup_check(out) else 0)
