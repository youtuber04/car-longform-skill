# -*- coding: utf-8 -*-
"""build_props 를 OUT/_render 전용 경로로 실행 + 자막 theme "clean"(흰 알약 배경·남색 글자·파랑 강조).
실행: python props_render.py <OUT> [--theme clean|default]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_props as bp
OUT = Path(sys.argv[1]).resolve()
theme = sys.argv[sys.argv.index("--theme") + 1] if "--theme" in sys.argv else "clean"
bp.PUBLIC = OUT / "_render" / "public"
bp.PROPS_OUT = OUT / "_render" / "src" / "props.json"
bp.build(OUT)
p = json.loads(bp.PROPS_OUT.read_text(encoding="utf-8"))
if theme != "default":
    p["theme"] = theme
bp.PROPS_OUT.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
print("props ->", bp.PROPS_OUT, "씬", len(p.get("scenes", [])), "자막 테마", p.get("theme", "default"))
