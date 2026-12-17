# 국뽕영상ai자동화

**키워드** + 영상 길이(분) 입력 → (한국어면 영어로 번역) → 유튜브→틱톡→인스타→페북에서 소스 영상 5~11개 다운로드(롱폼+숏폼)
→ 영상 분석 → 길이에 맞춘 한국어 대본 → TTS → **다운로드 실사 컷 편집 + 푸티지 위 모션그래픽 오버레이** →
**편집 가능한 Remotion** 롱폼 영상(기본 16:9). 녹색 텍스트카드 + 하단 카라오케 자막. **AI 사진/영상 생성 없음(실사 소스만).**

## 파이프라인
0. **제일 먼저 물음**: `1. 대본 넣기` / `2. 자동 대본작성` — 1번이면 준 대본을 그대로 씬으로, 2번이면 소스 분석해 대본 작성
1. 키워드 → 영어 번역 → `source_videos.py` 로 소스 영상 다운로드 (`OUT/source/`)
2. (2번 모드)소스 분석(watch) → `OUT/scenes.json` (대본 + 연출)
3. `tts_scenes.py` → 내레이션 TTS (`OUT/audio/NN.wav`)
4. `prepare_footage.py` (소스 컷 정리) + `motion_scenes.py` (푸티지 위 모션 오버레이)
5. `build_props.py` → `remotion/src/props.json` + `remotion/public/`
6. `npx remotion studio`(편집) / `npx remotion render`(출력)

자세한 절차는 [SKILL.md](SKILL.md), 데이터 규칙은 [references/scenes-schema.md](references/scenes-schema.md),
소스 수급은 [references/source-videos.md](references/source-videos.md), 모션은 [references/motion-graphics.md](references/motion-graphics.md),
보이스는 [references/voices.md](references/voices.md).

## 최초 1회 설치 (Remotion)
```bash
cd "~/.claude/skills/국뽕영상ai자동화/remotion"
npm install
```
- Node 18+ 필요. 설치 후 `npx remotion studio` 로 열림.
- 폰트는 `@remotion/google-fonts`(Black Han Sans / Gothic A1)를 렌더 시 자동 다운로드.

## 편집 포인트 (사용자가 직접 수정)
- **내용**: `remotion/src/props.json` — 씬 순서, 카드 문구/위치, 모션, 자막, start_sec 등.
  (보통은 `OUT/scenes.json` 을 고치고 `build_props.py` 재실행이 더 안전)
- **디자인**: `remotion/src/components/` — TextCard(카드 스타일), Subtitles(자막), Footage 모션.
- **모션 오버레이 패널 크기**: scenes.json 의 motion 씬 `media.box`(기본 `[260,120,260,300]`).

## 재사용 출처
`coupang-shorts`·`뉴스영상자동화ai` 스킬의 검증된 스크립트를 재사용:
`engines/engine_kie.py`(kie.ai TTS), `align.py`(Vosk), `blur_text.py`(OCR),
`download.py`/`source_videos.py`(yt-dlp), `toolpaths.py`, `assets/vosk`, `assets/fonts`.

## 비용
TTS(소액, kie 크레딧)만. **AI 이미지/영상 생성 없음.** Remotion 로컬 렌더·소스 다운로드는 무료.
