# 모션그래픽 장면 (HyperFrames) — 푸티지 위 오버레이

## 0. 기본 스타일 = card_templates v2 '노랑·검정 화려한 카드' (scripts/card_templates.py)
**현재 기본(v2, 2026-10-22 사용자 요청)**: 레퍼런스 쇼츠 https://youtube.com/shorts/sBawrl18I9g 처럼 화려하게,
단 **모션이 화면 100% 를 차지하면 안 된다** — 실사 위 좌/우 카드로만.
- 포인트 색 `#FFD21E`(노랑) + 검정 카드, 노란 글로우 테두리, 빛이 쓱 지나가는 `.shine` 스윕.
- 카운터: 노란 3D 숫자 타일 + 칩 라벨, 착지 순간 펄스 + 링·파티클 버스트. (천 단위 콤마 → 연도는 쓰지 말 것)
- 비교: 흐린 쪽 vs 노랗게 빛나는 쪽, `>>>` 셰브론, 기울어진 도장(note) + 흔들림.
- 목록: 번호 타일이 노랗게 차오르고 항목마다 ✓ 체크가 그려짐(최대 4개).
- 인용: 점선 말풍선 + 꼬리 + 노란 따옴표. 헤드라인: 단어 팝 + 노란 마커 상자. 키네틱: 단어 팝, 마지막 단어 노란 상자 + 버스트.
- 카드 3D 회전 등장(back.out), 크기 1.25배(4항목 목록은 1.12배). 홀수 씬 왼쪽/짝수 씬 오른쪽.
- 애니메이션 시각은 `audio_fx.py` 효과음 시각과 맞물려 있다(카운터 0.12→착지, 비교 0.52, 목록 0.16+간격×i 등). 한쪽만 바꾸지 말 것.
- HyperFrames 제약: CSS filter·display/visibility 애니메이션 금지(탐색 렌더에서 깨짐).

### 0-1. 참고: prompt-motion.com (사용자 지정 2026-10-23) → Cinetic 원칙
https://prompt-motion.com/ 은 Claude 로 만든 모션그래픽 약 200편(Kinetic type·Charts·Diagrams·Photos 등)과 그 프롬프트 모음.
개별 프롬프트는 한 줄 요청이라 규칙이 없고, 실제 규칙은 그 사이트가 소개한 스킬 **Cinetic**(github.com/Leonxlnx/cinetic, MIT,
`references/motion-tokens.md`·`taste-and-slop.md`·`copy-and-type.md`)에 있다. 우리 카드(노랑·검정, 실사 위 오버레이)에 맞는 것만 적용:
- **들어올 땐 빠르게 와서 감속 안착(expo.out ≈ cubic-bezier(.16,1,.3,1)), 나갈 땐 천천히 시작해 가속.** 선형(linear)은 배경 흐름에만.
- **글자는 절대 튀지 않는다(오버슈트 0).** 헤드라인·키네틱 단어·목록 항목·인용 화자 = expo.out. 튀는 스프링이 '생성된 티'의 1순위.
- **오버슈트는 '진짜 착지'에만, 약 1~7%**: 숫자 타일 착지·비교의 강조 카드·번호 배지(back.out(1.4)). 카드가 '도착'하는 것은 착지가 아니다.
- **한 순간에 주인공 모션 1개 + 보조 2개까지.** 멈춤도 연출 — 모든 게 계속 흔들리면 소음.
- **한 화면에 읽을 문장은 하나, 8단어 이하.** 문장 하나를 통째로 한 번에 띄우지 말고 1~4단어 조각으로(키네틱/헤드라인).
- **읽을 시간 확보**: 결과(숫자·강조)는 최소 max(2초, 1.4초 + 단어당 0.27초) 유지. 우리 카드는 씬 끝까지 정지 유지라 충족.
- **세는 숫자는 고정폭 숫자(tabular-nums)** — 카운트 중 폭이 흔들리지 않게(card_templates 적용).
- 페이드는 10~14프레임 부드럽게(sine/smooth). 페이드아웃에 out 계열을 쓰면 첫 프레임에 반이 사라져 '툭' 끊긴다.
- 참고만 하고 **따르지 않는 것**: Cinetic 은 네온·글로·반짝이·보라·주황을 금지하지만, 사용자가 요청한 v2 '노랑 화려한 카드'
  (레퍼런스 쇼츠 sBawrl18I9g)를 우선한다 — 글로·반짝이는 유지하되 과하게 늘리지 않는다.

아래는 v1(revid.ai '떠 있는 카드') 때의 원칙 — 배치 규칙은 그대로 유효하고, 색·장식만 v2 로 바뀌었다.
참고: https://www.revid.ai/claude-motion-graphics (Claude 로 만든 인기 모션그래픽 64편 + 프롬프트).
특히 #38 '토킹헤드 + 모션 컷어웨이', #41 '키네틱 자막 설명 영상', #49 'pricing in motion'(HyperFrames 제작).
상위작 공통점(페이지 통계): 첫 프레임부터 결과를 보여줌 59%, 빠른 컷 77%.
이를 16:9 롱폼 실사 위에 옮긴 규칙 — counter/compare/list/quote/headline/kinetic 6종이 이 템플릿을 쓴다:
- **고정 크기 어두운 박스 금지** → 내용 크기에 맞춘 카드를 화면 **왼쪽 또는 오른쪽**에 띄운다(씬 id 홀수=왼쪽,
  짝수=오른쪽, `media.side` 로 지정 가능). 카드 쪽만 옅은 그라데이션 그늘, 반대쪽 실사는 그대로 보인다.
- **작은 라벨(포인트 색) + 큰 세리프 숫자(함초롬바탕 Bold) + 짧은 부연** — 편집 디자인.
- **비교 = 카드 두 장**, 강조할 쪽(오른쪽)만 주황 테두리·옅은 주황 배경, 화살표가 그려지며 연결.
- **헤드라인 = 박스 없이 큰 글자**, 핵심 단어에 주황 형광펜이 쓱 칠해짐(`accent_word_index`).
- **키네틱 = 가운데, 한 단어씩 튀어나옴**, 마지막 단어만 포인트 색.
- **등장 0.4초 안에 끝**(첫 프레임부터 내용이 보이게), 이후 장면 끝까지 정지 유지(퇴장 애니메이션 없음).
- 숫자 카운트는 HyperFrames 가 프레임 단위로 탐색해 렌더하므로 **프레임마다 값을 미리 계산해 `tl.set`** 으로 넣는다
  (onUpdate 는 탐색 중 호출되지 않는다 — registry count-up 블록과 같은 방식).
- bars/line 은 registry 블록(아래 1장) 그대로 쓰고 패널 축소 방식(`media.box`)으로 올린다.

**CapCut 레이어용 투명본**: `python motion_scenes.py OUT --overlay-only` → `media/NN_overlay.mov`
(배경 실사 없는 카드만, ProRes 4444 알파, 6초 ≈ 130MB). `capcut_export.py` 가 V1 실사 + V2 이 투명본으로 나눠 넣는다.

Remotion 영상 중간에 **HyperFrames 로 렌더한 모션그래픽 mp4** 를 한 장면으로 끼운다.
**모션그래픽은 전체화면이 아니다**: 실사 푸티지가 전체화면으로 깔리고(`bg`), 그 위에 모션그래픽이
**화면 일부 패널로만** 올라간다(1920×1080 으로 렌더한 뒤 패널 크기 `box` 로 축소). 그래서 거의 모든
motion 씬은 `bg`(실사 푸티지 경로)를 넣는다. 그 장면에서도 TTS 내레이션과 하단 자막은 Remotion 이
그대로 얹는다(모션 클립·푸티지 원본 모두 무음).

- 렌더: `python "SKILL_DIR/scripts/motion_scenes.py" "OUT"` (TTS 생성 **후** 실행 — 장면 길이 = 그 씬 TTS 길이)
- 템플릿: `SKILL_DIR/hyperframes/` (registry 블록 + 한글 폰트). 작업 사본은 `OUT/motion/`.
- 필요: HyperFrames 플러그인(`claude plugin install hyperframes@hyperframes`). 렌더용 크롬·ffmpeg 경로는 스크립트가 자동으로 잡는다.

## 1. 쓸 수 있는 종류 (media.kind + media.vars)

| kind | 바탕 블록 | 대본에서 이런 문장일 때 | vars |
|---|---|---|---|
| `counter` | registry `count-up`(소수점 지원 수정) | 숫자 하나가 핵심("64.8% 늘었다") | `label`, `end`, `start`(0), `decimals`, `prefix`, `suffix`, `sub` |
| `bars` | `news-bars`(registry data-chart 연출) | 항목·시점 2~6개 크기 비교 | `title`, `subtitle`, `labels[]`, `values[]`, `valueLabels[]`, `highlight`, `source` |
| `line` | `news-line`(registry mk-line-graph 연출) | 시간에 따른 증감·추세 | `title`, `subtitle`, `labels[]`, `values[]`, `valueLabels[]`, `source` |
| `compare` | `news-compare` | "A에서 B로" 전후 변화 하나 | `title`, `left_label`, `left_value`, `right_label`, `right_value`, `note` |
| `quote` | `news-quote` | 전문가·당사자 발언 인용 | `quote`(기사 원문 그대로), `speaker`, `role` |
| `list` | `news-list` | 원인·대책 등 2~4개 나열 | `title`, `items[]` |
| `headline` | registry `headline-slam`(한글 폭 보정) | 핵심 주장 한 문장·섹션 시작 | `text`(12자 안팎), `accent_word_index` |
| `kinetic` | registry `kinetic-center-build`(한글 폭 보정) | 단어가 쌓이며 의미가 완성되는 문장 | `text`(4~6단어) |

**실사 배경(모든 kind, 사실상 필수)**: `media.bg`(OUT 기준 영상 경로, 예 `"footage/alone.mp4"`) + `media.bg_start`(초).
실사 푸티지를 **전체화면**으로 깔고 그 위에 모션그래픽을 **패널**로 올린다(전체화면 모션 금지). `bg` 가 없으면
그라데이션 배경으로 폴백하지만, 이 스킬에선 거의 항상 `bg` 를 넣는다(그 문장 내용에 맞는 받은 클립).
**패널 크기 조절(선택)**: `media.box` = `[left, top, right, bottom]` 화면 여백(px). 기본 `[260,120,260,300]`.
블록은 전체화면용이라 아래 25%(자막 자리)를 비워 두는데, 패널 안에선 그 부분(블록 y>864)을 잘라내고
위쪽만 패널에 맞춰 넣는다 → 같은 패널에서 글자가 약 20% 커진다. 패널 그늘은 불투명도 0.72~0.80
(배경에 글자가 많은 화면이어도 읽히게). 시험 렌더 결과로 정한 값이다.
값을 키우면 패널이 작아져 실사가 더 많이 보이고, 줄이면 모션그래픽이 커진다(하단 bottom 은 자막 자리이므로 300 이하로 줄이지 말 것).

예시 (scenes.json 씬):
```json
{"id": 9, "narration": "39세 이하 채무조정 신청자는, 4년 새 64.8% 늘었습니다.",
 "media": {"type": "motion", "kind": "counter",
   "vars": {"label": "39세 이하 채무조정 신청자", "end": 64.8, "decimals": 1,
            "prefix": "+", "suffix": "%", "sub": "2021년 → 지난해, 4년 새"}}, "cards": []}
{"id": 37, "narration": "인가 당시 평균 변제율이, 20대는 51.9%에서 42.9%로 떨어졌습니다.",
 "media": {"type": "motion", "kind": "compare", "bg": "footage/alone.mp4", "bg_start": 1,
   "vars": {"title": "20대 인가 당시 평균 변제율", "left_label": "2021년", "left_value": "51.9%",
            "right_label": "지난해", "right_value": "42.9%", "note": "빚을 감당할 여력이 줄었다"}}}
{"id": 74, "narration": "고용과 주거 지원을 하나로 묶어 관리하는 사회적 안전망을 갖춰야 한다고 말했습니다.",
 "media": {"type": "motion", "kind": "quote", "bg": "footage/lecture.mp4",
   "vars": {"quote": "고용·주거 지원을 하나로 묶어 관리하는 사회적 안전망을 갖춰야 한다",
            "speaker": "허창덕", "role": "영남대 사회학과 교수"}}}
```

## 2. 비율 맞춰 배정하기 (대본 분석 → 장면별 최적화)

목표 = scenes.json `motionRatio`(PHASE 0 에서 사용자가 고른 값, 기본 **0.6**). 0 이면 이 장 전체를 건너뛴다.

**배정 절차** (대본을 다 쓴 뒤, TTS 전에):
1. 씬마다 예상 길이 = 글자수 ÷ 7 (초). 전체 합 × motionRatio = 모션으로 채울 목표 초.
2. **1순위 — 데이터가 있는 문장**: 숫자·비교·추세·발언·나열이 있는 씬은 1장 표대로 kind 를 정한다.
   한 씬의 숫자가 다음 씬 설명으로 이어지면 두 씬을 같은 모션으로 묶지 말고, 앞 씬은 `counter`, 뒷 씬은
   `bars`/`compare` 처럼 **정보가 쌓이는 순서**로 나눈다.
3. **2순위 — 메시지 문장**: 1순위만으로 목표에 못 미치면 핵심 주장·전환·감정이 실린 문장을 `headline`/`kinetic`
   으로 만든다. 이때 그 문장 내용과 어울리는 실사를 `bg` 로 깔아 실사 장면처럼 보이게 한다.
4. **목표에 닿으면 멈춘다**. 나머지는 실사 푸티지(+필요시 녹색 stat 카드)로 둔다.
5. 배치 점검:
   - 같은 kind 를 2번 넘게 연달아 두지 않는다(카운터→카운터→카운터 금지). 종류를 번갈아 쓴다.
   - **모션 씬은 거의 전부 `bg`(실사 푸티지)를 넣는다** — 모션그래픽은 푸티지 위 오버레이이기 때문.
     연속되는 모션 씬은 서로 다른 클립을 `bg` 로 써서 화면 질감을 바꾼다(같은 클립이면 `bg_start` 를 다르게).
6. TTS 후 `motion_scenes.py` 가 실제 비율을 보고한다. 목표와 ±10%p 넘게 차이 나면 2~3단계로 씬을 더하거나 빼서 다시 렌더.

**종류별 규칙**
- **숫자는 기사 그대로**: 반올림·환산 금지. `decimals` 로 소수점 유지, `valueLabels` 로 "4만 979명" 같은 기사 표기를 쓴다.
- **최소 길이**: 모든 kind 2.5초 이상(짧으면 스크립트가 늘림). `quote`·`list` 는 **4초 이상** 권장 —
  내레이션이 짧으면 앞뒤 문장을 한 씬으로 합친다(읽을 시간이 없으면 역효과).
- **글자 길이**: label/title 한 줄(약 18자), headline 12자 안팎, kinetic 4~6단어, list 항목 22자 안팎, quote 3줄(약 60자) 이내.
- **카드 중복 금지**: motion 씬에는 녹색 `stat` 카드를 얹지 않는다 → `cards: []`.
- **하단 25% 비움**: Remotion 하단 자막 자리. 모든 블록이 이미 비워 두므로 새 블록도 지킨다.
- **`bg` 실사 고르기**: 그 문장 내용에 맞는 이미 받은 푸티지를 고르고, 같은 클립을 바로 앞뒤 씬과 겹치지 않게 `bg_start` 를 다르게.

## 3. 모션 명세 먼저 쓰기 (skillry 갤러리에서 정리한 프롬프트 기법)

[skillry.dev 의 Opus 5.5 영상 갤러리](https://skillry.dev/ai-videos/opus-5-5) 에서 결과가 좋았던 모션그래픽
프롬프트들의 공통 구조를 정리했다(원문 복사 아님 — 원본은 아래 링크에서 확인).
motion 씬을 만들거나 새 블록을 손볼 때 **이 순서로 짧은 명세를 먼저 쓰고** kind/vars 를 정한다.

1. **포맷을 숫자로**: 1920×1080, 30fps, 길이 = TTS 길이(초). 소리 없음(TTS 는 Remotion 이 담당).
2. **팔레트를 hex 로**: 이 스킬 기본 = 바탕 `#10221a`(짙은 녹색 그라데이션), 글자 `#f3f7f4`, 강조 `#ff9b2f`(주황),
   보조 `#6f8a7d`. "고급스럽게" 같은 형용사 대신 색값을 적는다.
3. **글꼴을 이름으로**: 숫자·제목 = Black Han Sans, 설명 = Gothic A1 Bold/Black.
4. **움직임 어휘를 수치로** (HyperFrames 원칙: 형용사는 숫자로):
   - 등장: 0.4~0.6s, `power3.out` / 숫자 카운트: 1.7s `sine.inOut` 후 착지 펄스 1.07배
   - 헤드라인: 1.6배 → 1배 `expo.out` + 3프레임 흔들림
   - 차트: 제목 와이프 0.6s → 격자 → 막대가 읽는 순서대로 0.18s 간격 성장 → 값 라벨 팝
   - 정지(HOLD): 착지 후 마지막 프레임까지 흔들지 않고 유지 → 내레이션이 끝날 때까지 읽힘
5. **비트를 내레이션에 묶기**: 숫자 착지·막대 완성 시점이 내레이션에서 그 숫자를 말하는 시점 근처에 오게.
   내레이션 앞부분에 숫자가 나오면 `counter`, 비교 설명이 길면 `bars`.
6. **한 화면 한 메시지**: 한 장면엔 숫자 하나 또는 비교 하나. 파티클·글로우·카메라 흔들림은 강조 한 번에만.
7. **스스로 검수**: 렌더 후 프레임을 뽑아(시작 직후 / 착지 / 마지막) 잘림·겹침·하단 자막 영역 침범을 확인하고 고친다.
   (갤러리의 설명 영상 제작 사례도 "완성 프레임을 보고 잘린 글자·겹침을 고친다" 단계를 둔다.)

참고한 갤러리 항목(구조·기법만 참고, 프롬프트는 일부만 공개됨):
- 수치·매출 그래프·애니메이션 텍스트 15초 모션: https://skillry.dev/ai-videos/opus-5-5/asei-ikarashi-437835
- Gemini TTS 내레이션 + 문장 단위 자막 동기화 설명 영상: https://skillry.dev/ai-videos/opus-5-5/tetsu-tetsu333-576886
- 포맷·hex 팔레트·키네틱 타이포·사운드 동기화를 명시한 릴: https://skillry.dev/ai-videos/opus-5-5/humzaakhalid-537875
- HyperFrames + GSAP 로 프레임 전부를 코드로 만든 모션그래픽: https://skillry.dev/ai-videos/opus-5-5/dheepanratnam-706454
- 글꼴·팔레트를 지정한 한 줄 변형 쇼릴: https://skillry.dev/ai-videos/opus-5-5/heyiamnick-119558

## 4. 새 블록 추가하기 (필요할 때)

```bash
node "<PLUGIN_ROOT>/skills/hyperframes/scripts/plugin-cli.mjs" catalog --query "<영어로 원하는 움직임>" --json
node "<PLUGIN_ROOT>/skills/hyperframes/scripts/plugin-cli.mjs" add <name> --json   # SKILL_DIR/hyperframes 에서 실행
```
`<PLUGIN_ROOT>` = `~/.claude/plugins/cache/hyperframes/hyperframes/<버전>`. 추가한 블록은 그냥 소스이므로 고쳐 쓴다.
한글로 쓰려면 반드시 확인할 것 (이번에 겪은 문제들):
- **폰트**: 블록 파일 안에 `@font-face`(assets/fonts/*.ttf)가 있어야 lint 통과·한글 정상 표시.
- **글자 폭**: 영문 기준(글자당 0.62em) 자동 맞춤은 한글에서 넘친다 → 한글 1.0em 으로 계산.
- **블록 자체 길이 상한**: 마운트 길이는 블록 길이를 못 넘어 그 시점에 사라진다.
  `motion_scenes.py` 의 `BLOCK_FILE` 에 등록하면 렌더 직전 길이를 씬 길이로 맞춰 준다.
- **루트는 index.html 하나**: 장면 html 을 프로젝트 최상위에 여러 개 두면 `multiple_root_compositions` 오류.
- **하드코딩 데이터**: `data-chart` 처럼 예시 데이터가 박힌 블록은 `getVariables()` 로 읽게 바꾼다(news-bars 참고).
- 렌더 전 `check --json` 으로 오류 0 확인(새 블록이면 `index.html` 로 써 놓고 검사).
