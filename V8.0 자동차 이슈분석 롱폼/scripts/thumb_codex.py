# -*- coding: utf-8 -*-
"""썸네일 = 코덱스(Codex, ChatGPT 계정)에게 시켜서 1장 만든다 — 2026-12-29 사용자 지시 "썸네일은 너가 코덱스 시켜서 올려야 된다".
Claude 는 지휘만: 샘플 양식 + 참고 사진 + 문구를 주고, 코덱스가 이미지 생성 도구로 그린다(직접 PIL 합성 금지, kie API 금지).
  python thumb_codex.py <작업폴더> --ref a.jpg [--ref b.jpg ...] --top "빨간 띠 문구" --small "작은 회색 한 줄" \
         --big1 "큰 글씨 1줄(흰색)" --big2 "큰 글씨 2줄(노랑·하늘)" [--scene "화면에 그릴 장면 설명"]
→ <작업폴더>/thumb_codex.png (마지막 줄에 경로). 한글 오탈자·화면은 Claude 가 반드시 눈으로 확인 → 틀리면 다시 시킨다.
업로드: python thumb_codex.py --set <영상ID> <썸네일> [--channel 팡드라이브]  (업로드 도구 로그인으로 thumbnails.set)
"""
import argparse, glob, shutil, subprocess, sys, time
from pathlib import Path

SAMPLE = Path.home() / ".claude/skills/V7.0 자동차 롱폼/assets/thumbnail_sample/sample_style_1.png"


def codex_exe():
    """코덱스는 업데이트마다 bin/<해시>/ 폴더가 바뀐다 → 가장 최근 것을 찾는다."""
    c = glob.glob(str(Path.home() / "AppData/Local/OpenAI/Codex/bin/*/codex.exe"))
    if not c:
        sys.exit("codex.exe 를 찾지 못했습니다(AppData/Local/OpenAI/Codex/bin).")
    return max(c, key=lambda p: Path(p).stat().st_mtime)


def set_thumb(vid, img, channel):
    sys.path.insert(0, str(Path.home() / ".claude/skills/V7.0 자동차 롱폼/scripts"))
    import youtube_upload as yu
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    p = Path(img)
    if p.suffix.lower() == ".png" and p.stat().st_size > 2_000_000:   # 유튜브 썸네일 한도 2MB → jpg 로
        from PIL import Image
        j = p.with_suffix(".jpg"); Image.open(p).convert("RGB").resize((1280, 720)).save(j, quality=90); p = j
    yt = build("youtube", "v3", credentials=yu.credentials(channel))
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(p))).execute()
    print("썸네일 교체 완료:", vid, p.name)


if len(sys.argv) > 1 and sys.argv[1] == "--set":
    ch = sys.argv[sys.argv.index("--channel") + 1] if "--channel" in sys.argv else "팡드라이브"
    set_thumb(sys.argv[2], sys.argv[3], ch)
    sys.exit()

ap = argparse.ArgumentParser()
ap.add_argument("work"); ap.add_argument("--ref", action="append", default=[])
ap.add_argument("--top", required=True); ap.add_argument("--small", default="")
ap.add_argument("--big1", required=True); ap.add_argument("--big2", required=True)
ap.add_argument("--scene", default="참고 사진의 장면을 크고 선명하게")
a = ap.parse_args()
W = Path(a.work).resolve(); W.mkdir(parents=True, exist_ok=True)
shutil.copy2(SAMPLE, W / "sample.png")
refs = []
for r in a.ref:
    rp = Path(r).resolve()
    if rp.parent != W:
        shutil.copy2(rp, W / rp.name)
    refs.append(rp.name)
out = W / "thumb_codex.png"; out.unlink(missing_ok=True)
prompt = f"""유튜브 썸네일 이미지 1장을 이미지 생성 도구로 만들어 줘.
- sample.png 는 스타일 샘플이야. 구도·글자 배치·색·굵기를 이 양식 그대로 따라 해.
- 참고 사진: {', '.join(refs)} — 이 사진들의 내용을 화면에 살려 줘. 장면: {a.scene}
- 16:9 가로(1280x720 비율). 고급스럽고 선명한 뉴스 썸네일 톤.
- 왼쪽 위: 빨간 사선 띠 안에 흰색·노란색 아주 굵은 한글: {a.top}
- 왼쪽 아래: 작은 회색 한 줄: {a.small}
- 그 아래 아주 큰 2줄(검은 외곽선): 1줄 흰색 "{a.big1}" / 2줄 노란색 "{a.big2}"
- 한글은 위 문구와 한 글자도 다르지 않게 정확히. 그 밖의 글자·로고·워터마크·사람 얼굴은 넣지 마.
완성되면 이미지를 이 폴더에 {out.name} 로 저장해 줘."""
cmd = [codex_exe(), "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", str(W), "-i", "sample.png"]
for r in refs:
    cmd += ["-i", r]
cmd.append("-")
print("코덱스에게 썸네일 요청…", flush=True); t = time.time()
with open(W / "codex.log", "w", encoding="utf-8") as f:
    try:
        subprocess.run(cmd, cwd=W, stdout=f, stderr=subprocess.STDOUT, timeout=900, input=prompt.encode("utf-8"))
    except subprocess.TimeoutExpired:
        f.write("\n[시간 초과]\n")
if not out.is_file():   # 저장을 못 했으면 코덱스 생성 이미지 폴더에서 가장 새 것
    new = [f for f in (Path.home() / ".codex" / "generated_images").rglob("*")
           if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".webp") and f.stat().st_mtime > t]
    if new:
        shutil.copy2(max(new, key=lambda f: f.stat().st_mtime), out)
ok = out.is_file() and out.stat().st_size > 50_000
print("코덱스 %s (%.0f초)" % ("성공" if ok else "실패 — codex.log 확인", time.time() - t))
print("결과:", out if ok else "없음")
