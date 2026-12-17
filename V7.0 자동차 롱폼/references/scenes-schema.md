# scenes.json 작성 규칙 (클로드가 작성하는 대본·연출 설계서)

이 파일 하나가 영상의 뼈대다. 클로드가 **다운로드한 소스 영상들**을 분석해 작성하고, 이후 스크립트들이
TTS·미디어·자막을 채워 Remotion props.json 으로 변환한다.
**이 스킬은 AI 사진/영상을 만들지 않는다 — 모든 씬은 `footage`(다운로드 실사) 또는 `motion`(푸티지 위 오버레이).**

## 전체 구조
```json
{
  "title": "영상 제목",
  "voice": "Charon",
  "format": {"width": 1920, "height": 1080, "fps": 30},
  "subtitles": true,
  "scenes": [ { ...씬... }, ... ]
}
```
- `voice`: 샘플로 고른 보이스명. tts_scenes 가 이걸로 생성.
- `format`: 가로 뉴스=1920x1080. 세로면 1080x1920.
- `subtitles`: 하단 카라오케 자막 on/off.
- `motionRatio`(0~0.9, 기본 0.6): 전체 길이 중 모션그래픽(HyperFrames) 장면 비율. PHASE 0 에서 사용자가 고른 값.
  배정 절차는 [motion-graphics.md](motion-graphics.md) 2장.
- `subtitleMaxChars`(선택, 기본 22): 자막 한 줄 최대 글자수. 자막은 **항상 한 줄**이고,
  내레이션이 길면 이 길이씩 끊어서 말하는 순서대로 다음 줄로 넘어간다.

## 씬 하나
```json
{
  "id": 1,
  "narration": "실제로 TTS가 읽을 문장. 자막도 이 문장 그대로 나온다(축약 금지).",
  "media": {
    "type": "footage",
    "clip": "intro_crowd",
    "query": "korean street food market crowd foreigner",
    "motion": "zoom_in"
  },
  "cards": [
    {"type": "stat", "label": "하루 방문객", "value": "3만 명",
     "sub": "광장시장", "at": 0.3, "dur": 4.0, "pos": "top-left"}
  ]
}
```

### media.type
| type | 설명 | 채우는 것 |
|---|---|---|
| `footage` | **다운로드한 실사 영상** (인트로·본문 전부) | `clip`(클립 키) + `query`(장면 메모). prepare_footage 가 `src`/`start_sec` 채움 |
| `motion` | HyperFrames 모션그래픽 8종(counter/bars/line/compare/quote/list/headline/kinetic), **푸티지 위 오버레이** | `kind` + `vars` + `bg`(실사 푸티지 경로, 기본). motion_scenes 가 src 생성. [motion-graphics.md](motion-graphics.md) |
| `image` | 직접 준비한 사진(선택) | `src` |

- **`ai_image`·`ai_video` 는 이 스킬에서 쓰지 않는다**(AI 생성 금지). 소스가 모자라면 받은 다른 클립을 재사용한다.
- `motion`(연출): `zoom_in`(기본, 푸티지 살짝 당김) / `zoom_out` / `pan_left` / `pan_right` / `none`.
  모션그래픽 씬은 motion_scenes 가 `motion: "none"` 으로 고정(그 위에 Remotion 줌을 겹치지 않음).
- footage 는 prepare_footage 가 `"src": "footage/intro_crowd.mp4"`, `"start_sec": 5.0` 를 자동으로 채운다.
- motion 씬의 `bg`(실사 배경)·`bg_start`·`box`(오버레이 패널 여백)는 [motion-graphics.md](motion-graphics.md) 참고.

### cards (영상 위 텍스트 오버레이)
| type | 필드 | 쓰임 |
|---|---|---|
| `stat` | label / value / sub | 레퍼런스의 녹색 카드(윗줄 설명 + 큰 숫자 + 아랫줄) |
| `title` | text | 큰 제목 한 줄 |
| `lower_third` | text | 하단 소제목 띠 |

공통: `at`(씬 안에서 등장 초), `dur`(표시 초), `pos`(top-left/top-right/top-center/
center/bottom-left/bottom-right), `accent`(강조색, 기본 주황 #ff9b2f).

## 작성 원칙
- **분량**: PHASE 0 에서 입력받은 영상 길이 × 약 420자(한국어 TTS 실측 1분≈420자).
  예: 7분 ≈ 2,900자, 10분 ≈ 4,200자. 씬은 보통 한 문장~두 문장 단위로
  잘게 쪼갠다(씬 길이 = 그 문장 TTS 길이). 그래야 자막·컷 전환이 자연스럽다.
- **인트로(앞 ~20초)**: 받은 소스 영상 중 가장 강한 장면 2~4컷(`footage`) + stat/title 카드로 후킹. (AI 사진 쓰지 않음)
- **본문**: 전부 `footage` 실사(다운로드한 유튜브/틱톡/IG/FB 영상). 내용에 맞는 장면을 `query` 로 메모해 둔다.
  적당한 장면이 없으면 받은 **다른 클립을 재사용**하거나 씬을 줄인다(AI 로 만들지 않는다).
- **자막 = 내레이션 원문**. 카라오케 단어 하이라이트가 음성과 맞으려면 반드시 동일해야 한다.
- 숫자·기간·금액 같은 핵심 포인트는 `stat` 카드로 강조.
- **사실관계**: 받은 소스 영상에 담긴 사실만. 추측·과장 금지. 출처가 불명확하면 단정하지 않는다.
