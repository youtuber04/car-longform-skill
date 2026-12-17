mkdir -p /e/tmp_longform
set -e
S=~/.claude/skills/"V7.0 자동차 롱폼"/scripts
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" check   # 목록 모션은 내레이션이 항목을 차례로 읽어야 함(2026-11-17)
# (2026-11-21 kie API 전면 금지 — 하이톤은 VoxCPM 다른 시드로 다시: _vox_cand.py + _pick_take.py)
PYTHONIOENCODING=utf-8 python "$S/trim_tail.py" "$PWD"   # TTS 끝나면 바로 다음 장면 — 문장 끝 무음 자르기 (2026-11-18)
PYTHONIOENCODING=utf-8 python build.py render
if [ -s _nat.json ]; then PYTHONIOENCODING=utf-8 python "$S/test_sound_breaks.py" "$PWD" | tail -1; fi   # build render 가 scenes.json 을 다시 쓰면 원본 소리 장면이 빠진다(2026-11-22 FSD v15)
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" apply | tail -1   # 노드별 설명·대본 끝까지 모션 유지(2026-11-13)
PYTHONIOENCODING=utf-8 python "$S/hdr_to_sdr.py" "$PWD" | tail -1   # HDR 배경이면 모션이 회색으로 나온다(2026-11-13)
if [ -s _redo_motion.txt ]; then TEMP='E:\tmp_longform' TMP='E:\tmp_longform' PYTHONIOENCODING=utf-8 python "$S/render_motion_iso.py" "$PWD" --workers 4 --only $(cat _redo_motion.txt) | tail -2; fi
PYTHONIOENCODING=utf-8 python "$S/fix_black_head.py" "$PWD" | tail -1
for f in charts/*_full.mp4; do ~/ffmpeg/bin/ffmpeg.exe -v error -i $f -vf "signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=_check/y.txt" -f null - ; printf "%s " $(basename $f); awk -F= '/YDIF/{print $2}' _check/y.txt | awk '{if($1<1.2){r++; if(r>m)m=r}else r=0}END{print m}'; done
PYTHONIOENCODING=utf-8 python "$S/wb_audio.py" "$PWD" | tail -1
PYTHONIOENCODING=utf-8 python "$S/sfx_calm.py" "$PWD" | tail -1
PYTHONIOENCODING=utf-8 python chart_sfx.py
mkdir -p _bgm && rm -f _bgm/*.mp3 && cp "$S/../assets/bgm_carreview_upbeat/"bgm_*.mp3 _bgm/   # GV90 승인곡 4곡 그대로 (2026-11-12)
PYTHONIOENCODING=utf-8 python "$S/gemini_bgm_mix.py" "$PWD" --volume 0.04 | tail -1
PYTHONIOENCODING=utf-8 python "$S/motion_nodes.py" "$PWD" cut | tail -1
TEMP='E:\tmp_longform' TMP='E:\tmp_longform' PYTHONIOENCODING=utf-8 python "$S/assemble_ffmpeg.py" "$PWD" | tail -3
OUT_DIR="$PWD" PYTHONIOENCODING=utf-8 python "$S/freeze_gate.py" final.mp4 > _freeze.log 2>&1 || true
echo "정지 $(grep -c '^정지' _freeze.log)곳"
