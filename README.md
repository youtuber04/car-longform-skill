# 자동차 롱폼 스킬 (V8.0 자동차 이슈분석 롱폼 + V7.0 자동차 롱폼)

Claude Code 스킬 두 개를 함께 올린 저장소입니다.

| 폴더 | 내용 |
|---|---|
| `V8.0 자동차 이슈분석 롱폼/` | 최신 스킬(2026-12-14). 정정표, 뉴스풍 댓글 카드, 인포그래픽, 깨끗한 클립 배정(화이트리스트+얼굴 검사) |
| `V7.0 자동차 롱폼/` | V8.0이 불러 쓰는 기본 스킬. 대본 유사도 관문, VoxCPM2 목소리, 모션·조립·배경음악 스크립트 |

## 설치
두 폴더를 그대로 `~/.claude/skills/` 아래에 복사합니다(V8.0은 V7.0의 `scripts`를 경로로 참조).

## 저장소에서 뺀 것 (직접 준비)
- `.env`, `.env.local` — API 키 (`.env.example` 참고)
- `remotion/node_modules` — `remotion` 폴더에서 `npm install`
- `assets/vosk` — 한국어 Vosk 모델(vosk-model-small-ko-0.22) 별도 다운로드
- `assets/voice_ref` — 개인 목소리 샘플(본인 목소리 wav를 넣어 사용)
- 옛 백업 파일(`*.bak*`), `__pycache__`
