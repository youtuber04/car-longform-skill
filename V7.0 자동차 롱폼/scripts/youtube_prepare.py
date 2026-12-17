# -*- coding: utf-8 -*-
"""YouTube 업로드 준비 — 썸네일 4장 자동선정 + 제목/설명/태그 추출 (팡피디 V2.0 롱폼용).

V1.0 산출물 구조(PHASE 4.9) 를 그대로 읽는다:
  OUT/완성본영상/<제목>.mp4            ← 업로드할 마스터링 영상(_휴대폰용 은 제외)
  OUT/썸네일/썸네일_1.jpg ~ _4.jpg      ← 후보 썸네일 4장
  OUT/설명.txt                          ← [제목]/[설명]/[태그](30개)/[해시태그]
  (설명.txt 없으면 OUT/제목,영상,해시태그/제목_설명_해시태그.txt 로 폴백)

동작:
  1. 썸네일 4장을 선명도(Laplacian 분산)·대비·밝기로 점수화해 롱폼 썸네일로 가장 강한 1장을 고른다.
  2. 메타(제목·설명·태그·해시태그)를 TXT 에서 파싱한다.
  3. OUT/youtube_upload.json 을 쓴다(status=pending). 실제 업로드는 Claude in Chrome 으로 수행한다.

네트워크·키·과금 없음. (업로드는 OAuth API 가 아니라 로그인된 실제 크롬에서 Claude in Chrome 으로 한다.)

CLI:
  python youtube_prepare.py <OUT>                 # 한 영상
  python youtube_prepare.py <상위폴더>            # 하위 OUT 들을 일괄
  python youtube_prepare.py <OUT> --json          # JSON 만 출력
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def parse_meta(txt_path: Path) -> dict:
    """[제목]/[설명]/[태그]/[해시태그] 섹션 파싱. 태그는 쉼표/줄바꿈 구분."""
    text = txt_path.read_text(encoding="utf-8")
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            current = s[1:-1].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)

    def joined(*keys: str) -> str:
        for k in keys:
            if k in sections:
                return "\n".join(sections[k]).strip()
        return ""

    def tag_list(*keys: str) -> list[str]:
        raw = joined(*keys)
        return [t.strip().lstrip("#") for t in raw.replace("\n", ",").split(",") if t.strip()]

    return {
        "title": joined("제목").splitlines()[0].strip() if joined("제목") else "",
        "title_block": joined("제목"),
        "description": joined("설명"),
        "tags": tag_list("태그"),
        "hashtags": tag_list("해시태그"),
    }


def score_thumbnail(path: Path) -> dict:
    """선명도·대비·밝기로 썸네일 점수화. 선명하고 대비가 높을수록 유리."""
    try:
        buf = np.fromfile(str(path), dtype=np.uint8)  # 한글 경로 대응
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    except Exception:
        img = None
    if img is None:
        return {"path": str(path), "score": -1.0, "error": "decode_failed"}
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast = float(gray.std())
    brightness = float(gray.mean())
    if brightness < 60:
        bright_factor = brightness / 60.0
    elif brightness > 200:
        bright_factor = max(0.0, (255 - brightness) / 55.0)
    else:
        bright_factor = 1.0
    norm_sharp = min(sharpness / 500.0, 1.0)
    norm_contrast = min(contrast / 70.0, 1.0)
    score = (0.6 * norm_sharp + 0.4 * norm_contrast) * bright_factor
    return {
        "path": str(path),
        "sharpness": round(sharpness, 1),
        "contrast": round(contrast, 1),
        "brightness": round(brightness, 1),
        "score": round(score, 4),
    }


def pick_video(out: Path) -> Path:
    vids = sorted((out / "완성본영상").glob("*.mp4"))
    # _휴대폰용 은 제외하고 마스터링 원본을 올린다.
    full = [v for v in vids if "휴대폰용" not in v.name]
    chosen = full or vids
    if not chosen:
        raise FileNotFoundError(f"{out}: 완성본영상/*.mp4 없음")
    return chosen[0].resolve()


def pick_thumbs(out: Path) -> list[Path]:
    tdir = out / "썸네일"
    thumbs = sorted(tdir.glob("썸네일_*.jpg")) or sorted(tdir.glob("썸네일_*.png"))
    if not thumbs:  # 폴백: 폴더의 아무 이미지
        thumbs = sorted(list(tdir.glob("*.jpg")) + list(tdir.glob("*.png")))
    # _배경/_샘플비교 등 하위 작업폴더 산출물은 제외(바로 아래 파일만).
    thumbs = [t for t in thumbs if t.parent == tdir]
    if not thumbs:
        raise FileNotFoundError(f"{out}: 썸네일/썸네일_*.jpg 없음")
    return thumbs


def find_meta_txt(out: Path) -> Path:
    for cand in (out / "설명.txt", out / "제목,영상,해시태그" / "제목_설명_해시태그.txt"):
        if cand.is_file():
            return cand
    found = next(out.rglob("제목_설명_해시태그.txt"), None)
    if found:
        return found
    raise FileNotFoundError(f"{out}: 설명.txt / 제목_설명_해시태그.txt 없음")


def is_out_dir(folder: Path) -> bool:
    return (folder / "완성본영상").is_dir() or (folder / "scenes.json").is_file()


def prepare_one(out: Path) -> dict:
    video = pick_video(out)
    thumbs = pick_thumbs(out)
    meta = parse_meta(find_meta_txt(out))

    scored = [score_thumbnail(t) for t in thumbs]
    best = max(scored, key=lambda s: s["score"])
    best_index = scored.index(best) + 1

    # 롱폼 정보/뉴스 영상: #Shorts 안 붙인다. 설명 끝에 해시태그(설명.txt 의 해시태그, 최대 10개).
    description = meta["description"].rstrip()
    hashtags = ["#" + h for h in meta["hashtags"][:10]]
    if hashtags:
        description = description + "\n\n" + " ".join(hashtags)

    data = {
        "out": out.name,
        "video_path": str(video),
        "title": meta["title"],
        "title_block": meta["title_block"],   # 제목 후보(대안 포함) 참고용
        "description": description,
        "tags": meta["tags"],
        "tags_text": ",".join(meta["tags"]),
        "hashtags": meta["hashtags"],
        "thumbnails": scored,
        "best_thumbnail": str(Path(best["path"]).resolve()),
        "best_thumbnail_index": best_index,
        "visibility": "unlisted",   # 일부공개(차량 리뷰 스킬, 사용자 지시 2026-10-25)
        "made_for_kids": False,
        "status": "pending",
        "youtube_url": None,
        "uploaded_at": None,
    }
    (out / "youtube_upload.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description="유튜브 업로드 준비(썸네일 선정+메타 추출, 롱폼)")
    ap.add_argument("folder", help="완성 OUT 폴더 또는 그 상위 폴더(여러 영상)")
    ap.add_argument("--json", action="store_true", help="결과를 JSON으로만 출력")
    args = ap.parse_args()
    root = Path(args.folder).resolve()
    if not root.is_dir():
        raise SystemExit(f"폴더 없음: {root}")

    targets = [root] if is_out_dir(root) else [
        p for p in sorted(root.iterdir()) if p.is_dir() and is_out_dir(p)
    ]
    if not targets:
        raise SystemExit(f"완성 OUT 폴더를 찾지 못함(완성본영상/ 필요): {root}")

    results = []
    for out in targets:
        try:
            results.append(prepare_one(out))
        except Exception as exc:  # noqa: BLE001 - 사실대로 보고
            results.append({"out": out.name, "status": "error", "error": str(exc)})

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    for r in results:
        if r.get("status") == "error":
            print(f"[오류] {r['out']}: {r['error']}", file=sys.stderr)
            continue
        idx = r["best_thumbnail_index"]
        print(f"[준비] {r['out']}")
        print(f"  제목: {r['title']}")
        print(f"  썸네일: 썸네일_{idx} 선정 (점수 {r['thumbnails'][idx-1]['score']})")
        print(f"  태그 {len(r['tags'])}개 · 해시태그 {len(r['hashtags'])}개 · 공개범위 일부공개")
        print(f"  영상: {r['video_path']}")
        print("  → youtube_upload.json 기록")


if __name__ == "__main__":
    main()
