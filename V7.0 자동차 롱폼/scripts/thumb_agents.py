# -*- coding: utf-8 -*-
"""썸네일 1장 — Claude 지휘, ① GPT 에이전트(Codex, ChatGPT 계정) → 한도·실패면 ② Gemini 에이전트(Antigravity CLI)
(사용자 지시 2026-11-21: kie API 금지, 샘플 양식을 주고 에이전트에게 시킨다)

python thumb_agents.py <작업폴더(thumb)> <실차사진.jpg> "1줄(흰색)" "2줄(노란색)" [--car "차 설명"] [--only gpt|gemini]
→ <작업폴더>/thumb_gpt.png 또는 thumb_gemini.png, 마지막 줄에 결과 경로 출력. 한글 오탈자·차 형태는 Claude 가 눈으로 확인할 것.
"""
import shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent / "assets" / "thumbnail_sample" / "sample_style_1.png"
import glob
_cx = glob.glob(str(Path.home() / "AppData/Local/OpenAI/Codex/bin/*/codex.exe"))   # 업데이트마다 해시 폴더가 바뀜 → 최신 것
CODEX = Path(max(_cx, key=lambda q: Path(q).stat().st_mtime)) if _cx else Path("codex_not_found")
AGY = Path.home() / "AppData/Local/agy/bin/agy.exe"

args = sys.argv[1:]
only = None
if "--only" in args:
    only = args[args.index("--only") + 1]; del args[args.index("--only"):args.index("--only") + 2]
car_desc = "실제 차"
if "--car" in args:
    car_desc = args[args.index("--car") + 1]; del args[args.index("--car"):args.index("--car") + 2]
W = Path(args[0]).resolve(); CAR = Path(args[1]).resolve(); L1, L2 = args[2], args[3]
W.mkdir(parents=True, exist_ok=True)
shutil.copy2(SAMPLE, W / "sample.png")
if CAR.parent != W:
    shutil.copy2(CAR, W / CAR.name)


def prompt(out_name):
    return f"""유튜브 썸네일 이미지 1장을 이미지 생성 도구로 만들어 줘.
- sample.png 는 스타일 샘플이야. 구도·글자 스타일을 이 양식 그대로 따라 해.
- {CAR.name} 는 {car_desc} 사진이야. 차 모양·그릴·헤드램프·바퀴·색은 이 사진 그대로 유지하고 다른 차로 바꾸지 마.
- 16:9 가로. 화면 위 2/3 에 이 차가 도로를 달리는 모습을 크게, 배경은 모션 블러, 차체 광택 강조.
- 아래 1/3 은 검은 그라데이션 띠, 아주 굵은 한글 고딕 2줄, 검은 외곽선:
  1줄(흰색): {L1}
  2줄(노란색): {L2}
- 한글은 위 문구와 한 글자도 다르지 않게 정확히. 다른 글자·로고·워터마크 넣지 마. 번호판 글자는 흐리게.
완성되면 이미지를 이 폴더에 {out_name} 로 저장해 줘."""


def run(cmd, log, timeout=900, stdin_text=None):
    with open(W / log, "w", encoding="utf-8") as f:
        try:
            subprocess.run(cmd, cwd=W, stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                           input=stdin_text.encode("utf-8") if stdin_text else None)
        except subprocess.TimeoutExpired:
            f.write("\n[시간 초과]\n")


res = None
if only in (None, "gpt") and CODEX.is_file():
    out = W / "thumb_gpt.png"; out.unlink(missing_ok=True)
    print("① GPT 에이전트(Codex)에게 요청…", flush=True); t = time.time()
    run([str(CODEX), "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", str(W),
         "-i", "sample.png", "-i", CAR.name, "-"], "codex.log", stdin_text=prompt(out.name))
    if not out.is_file():   # 저장을 못 했으면 Codex 생성 이미지 폴더에서 가장 새 것
        new = [f for f in (Path.home() / ".codex" / "generated_images").rglob("*") if f.is_file() and f.stat().st_mtime > t]
        if new:
            shutil.copy2(max(new, key=lambda f: f.stat().st_mtime), out)
    if out.is_file() and out.stat().st_size > 50_000:
        res = out
    print("  GPT %s (%.0f초)" % ("성공" if res else "실패 — 한도·거부", time.time() - t), flush=True)
if res is None and only in (None, "gemini") and AGY.is_file():
    out = W / "thumb_gemini.png"; out.unlink(missing_ok=True)
    print("② Gemini 에이전트(Antigravity)에게 요청…", flush=True); t = time.time()
    BRAIN = Path.home() / ".gemini" / "antigravity" / "brain"
    t_start = time.time()
    gp = prompt(out.name).replace(f"완성되면 이미지를 이 폴더에 {out.name} 로 저장해 줘.",
        "sample.png 와 " + CAR.name + " 는 이 폴더에 있으니 파일 읽기로 열어 봐. 이미지 생성 도구로 만들기만 하고 터미널 명령은 실행하지 마. 마지막 줄에 만든 이미지 파일의 전체 경로만 적어 줘.")
    run([str(AGY), "-p", gp, "--mode", "accept-edits", "--add-dir", str(W)], "gemini.log")
    new = [f for B in (BRAIN, BRAIN.parent.parent / "antigravity-cli" / "brain") if B.is_dir() for f in B.rglob("*") if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and f.stat().st_mtime > t_start]
    if new:
        shutil.copy2(max(new, key=lambda f: f.stat().st_mtime), out)
    if out.is_file() and out.stat().st_size > 50_000:
        res = out
    print("  Gemini %s (%.0f초)" % ("성공" if res else "실패", time.time() - t), flush=True)
print("결과:", res or "없음")
