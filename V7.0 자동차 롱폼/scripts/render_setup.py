# -*- coding: utf-8 -*-
"""OUT/_render 에 Remotion 렌더 사본을 만든다(스킬 remotion 폴더를 다른 영상·세션과 공유하지 않게).
src·설정 파일은 복사, node_modules 는 이 스킬 remotion/node_modules 로 정션(용량 0).
실행: python render_setup.py <OUT>"""
import shutil, subprocess, sys
from pathlib import Path
SKILL = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
R = OUT / "_render"
R.mkdir(exist_ok=True)
for f in ("package.json", "tsconfig.json", "remotion.config.ts"):
    shutil.copy2(SKILL / "remotion" / f, R / f)
if (R / "src").exists():
    shutil.rmtree(R / "src")
shutil.copytree(SKILL / "remotion" / "src", R / "src", ignore=shutil.ignore_patterns("props.json"))
nm = R / "node_modules"
if not nm.exists():
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "New-Item -ItemType Junction -Path '%s' -Target '%s' | Out-Null" % (nm, SKILL / "remotion" / "node_modules")], check=True)
print("렌더 사본 준비:", R)
