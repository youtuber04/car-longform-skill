#!/bin/bash
# bash _thumb_codex.sh : 프로젝트 폴더에서 실행. 미리 thumb_codex/_prompt.txt(장면·글자) 와 ref_*.jpg(우리 영상 장면) 준비
# 결과: thumbnail.jpg (1280x720) → youtube_upload.py 가 자동으로 함께 올림
R="$PWD"; cd thumb_codex || exit 1
C=$(ls -t "$LOCALAPPDATA"/OpenAI/Codex/bin/*/codex.exe | head -1); I=(); for r in ref_*.jpg; do [ -f "$r" ] && I+=(-i "$r"); done
[ -f thumb.png ] && mv thumb.png "old_$(date +%H%M%S).png"
timeout 580 "$C" exec --skip-git-repo-check -s workspace-write --json "${I[@]}" - < _prompt.txt > _codex.log 2>&1
if [ ! -f thumb.png ]; then T=$(grep -oE '"thread_id":"[^"]+"' _codex.log | head -1 | cut -d'"' -f4); G=$(ls -t "$HOME/.codex/generated_images/$T"/*.png 2>/dev/null | head -1); [ -n "$G" ] && cp "$G" thumb.png; fi
[ -f thumb.png ] || { echo "썸네일 실패"; tail -c 500 _codex.log; exit 1; }
ffmpeg -v error -y -i thumb.png -vf "scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720" -q:v 2 "$R/thumbnail.jpg"; ls -la "$R/thumbnail.jpg"
