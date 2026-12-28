mkdir -p /e/tmp_bydre
set -eo pipefail
S=~/.claude/skills/"V7.0 자동차 롱폼"/scripts
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" check
PYTHONIOENCODING=utf-8 python "$S/trim_tail.py" "$PWD"
PYTHONIOENCODING=utf-8 python build.py render
if [ -s _nat.json ]; then PYTHONIOENCODING=utf-8 python "$S/test_sound_breaks.py" "$PWD" | tail -1; fi
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" apply | tail -1
PYTHONIOENCODING=utf-8 python "$S/hdr_to_sdr.py" "$PWD" | tail -1
MIDS=$(PYTHONIOENCODING=utf-8 python -c "import json;print(','.join(str(s['id']) for s in json.load(open('scenes.json',encoding='utf-8'))['scenes'] if s['media']['type']=='motion'))")
TEMP='E:\tmp_bydre' TMP='E:\tmp_bydre' PYTHONIOENCODING=utf-8 python "$S/render_motion_iso.py" "$PWD" --workers 4 --only "$MIDS" | tail -2
PYTHONIOENCODING=utf-8 python "$S/fix_black_head.py" "$PWD" | tail -1
# ── 실제 댓글 → 뉴스풍 카드로 해당 장면 덮어쓰기 (build render 뒤·조립 전) ──
PYTHONIOENCODING=utf-8 python _comment_cards.py "$PWD" | tail -3
PYTHONIOENCODING=utf-8 python "$S/wb_audio.py" "$PWD" | tail -1
PYTHONIOENCODING=utf-8 python "$S/sfx_calm.py" "$PWD" | tail -1
PYTHONIOENCODING=utf-8 python chart_sfx.py || true
mkdir -p _bgm && rm -f _bgm/*.mp3 && cp "$S/../assets/bgm_carreview_upbeat/"bgm_*.mp3 _bgm/
PYTHONIOENCODING=utf-8 python "$S/gemini_bgm_mix.py" "$PWD" --volume 0.04 | tail -1
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" cut | tail -1
# 전체 화면 설명 그래픽 연결(있을 때만)
[ -f _gfx_apply.py ] && PYTHONIOENCODING=utf-8 python _gfx_apply.py
TEMP='E:\tmp_bydre' TMP='E:\tmp_bydre' PYTHONIOENCODING=utf-8 python "$S/assemble_ffmpeg.py" "$PWD" | tail -3
test -s final.mp4 || { echo "완성본 없음"; exit 1; }
OUT_DIR="$PWD" PYTHONIOENCODING=utf-8 python "$S/freeze_gate.py" final.mp4 > _freeze.log 2>&1 || true
echo "정지 $(grep -c '^정지' _freeze.log)곳"
