---
name: V9.0 자동차롱폼
description: 팡피디 V9.0 자동차롱폼 — 자동차·전기차 이슈/정책/판매 분석 롱폼(8~15분). V8.0 자동차 이슈분석 롱폼을 통째로 복사하고 2026-12-20 「BYD 차주들의 후회」 재제작에서 사용자가 지적한 "대본에 매칭된 영상 소스가 거의 다 안 맞아"를 고친 판. 핵심 = ① 문장마다 '눈에 보이는 것'을 영어로 적고(_scene_visual.json) 모든 소스를 1초마다 CLIP 으로 분석해 그 문장에 가장 맞는 구간을 고르는 대본-화면 맞춤 배정(_match_assign.py) ② 대본에 나오는 개념(휴대폰 내비·견인차·정비소·지폐·운반선·계기판·트렁크 등)별로 크리에이티브 커먼즈 소스를 따로 받기 ③ 장면 번호+대본+배정 화면을 나란히 놓은 시트로 눈 검수 ④ 목소리는 돈벌자 서버 구글 TTS Charon ⑤ V8.0 의 뉴스풍 댓글 카드·인포그래픽·facescan·정지 0곳·배경음악 4%·출처표기 금지·팡드라이브 일부공개를 그대로. "V9.0 자동차롱폼", "V9.0", "자동차 롱폼 V9", "/V9.0 자동차롱폼" 요청에 쓴다. 사용자에게 보이는 글은 한국어만.
---

# 팡피디 V9.0 자동차롱폼

> **베이스 = 「V8.0 자동차 이슈분석 롱폼」(그 베이스는 「V7.0 자동차 롱폼」).** 무거운 파이프라인 스크립트(build.py·render_motion_iso·assemble_ffmpeg·freeze_gate 등)는 `~/.claude/skills/V7.0 자동차 롱폼/scripts` 를 그대로 쓰고, V8.0 의 댓글 카드·인포그래픽·facescan 규칙도 그대로 따른다(아래 요약). **V9.0 에서 바뀐 것은 ① 화면 배정 방식 ② 소스 받는 방식 ③ 목소리** 세 가지다.
> 확립 사례: 2026-12-20 「BYD 차주들의 후회」 재제작(작업 폴더 `팡피디영상제작/output/20261220_BYD차주후회`). 처음 판은 주제(byd·screen·repair…)별 소스 묶음에서 아무 구간이나 뽑아서 "내비가 멈췄다" 문장에 그냥 달리는 BYD 가 나오는 식이었고, 사용자가 "대본에 매칭된 영상 소스가 거의 다 안 맞아" 라고 지적했다.

## 0. 제작 순서
1. 주제/링크 받기 → 타겟 영상 자막·댓글(yt-dlp, V8.0 과 같음).
2. 사실 조사(WebSearch) → 정정표 보고 후 바로 제작(소주제 승인 안 묻는다). 예상·주장은 "제 견해로는".
3. 대본 `make_scenes.py --write` (문장 46자 이하, 10분 ≈ 공백 뺀 3,500자).
4. **목소리 = 구글 TTS Charon** — `python _google_tts.py` (§4).
5. **문장별 화면 묘사 작성 → 개념별 소스 받기 → CLIP 색인 → 맞춤 배정 → 시트 눈 검수 → 고치기 반복** (§1~3, V9.0 핵심).
6. facescan 루프 → `_motion_nodes.json` 의 `bg_items` 를 새 배정으로 갱신 → 화면 파일 지우고 `_run_noassign.sh` 로 렌더·조립 → 정지 0곳 확인.
7. 완성본 96컷 격자 눈 검수 → 휴대폰용 미리보기 → "올려/업로드" 승인 후 팡드라이브 일부공개(사용자가 미리 "완성되면 올려" 라고 했으면 바로).
8. 메모리에 업로드 id·교훈 기록.

## 1. 문장별 화면 묘사 (`_scene_visual.json`) — V9.0 핵심 ①
- 대본을 쓰자마자 **문장마다 "이 문장을 들을 때 화면에 보여야 할 것"을 영어로** 적는다. `{"장면id": "묘사1|묘사2"}` (CLIP 은 영어 글을 그림과 비교한다).
- 문장 뜻을 옮기는 게 아니라 **눈에 보이는 물건·장소**로 바꾼다. 예:
  - "업데이트 뒤 내비가 먹통" → `car dashboard touchscreen showing a navigation map`
  - "휴대폰 내비를 쓰라고" → `smartphone with navigation map mounted on a car dashboard`
  - "견인차를 불렀더니" → `tow truck carrying a broken car` / "명절 고속도로" → `highway traffic jam with many cars`
  - "수리 9.8일" → `mechanic repairing a car in a garage workshop` / "판금·도장" → `car body repair painting in a spray booth`
  - "390만 원" → `paper money banknotes` / "부품이 중국에서" → `car carrier ship loading cars at a port`
  - "계기판 오류 리콜" → `digital instrument cluster dashboard display` / "트렁크가 열리는" → `car tailgate trunk opening`
  - "메뉴·키보드·어색한 한글" → `close-up of a large touchscreen display on a car dashboard`
  - 일반 문장(도입·결론) → `BYD electric car driving on a road` 처럼 그 브랜드 차.
- 예시 전체: `scripts/_scene_visual_example.json` (BYD 편 143문장).
- 문자 메시지·사람 회의처럼 **CC 소스로 찍기 어려운 것은 가까운 화면(차 화면 손가락, 매장 건물)으로** 바꿔 적는다. 사람 얼굴이 필요한 묘사는 쓰지 않는다.

## 2. 개념별 CC 소스 받기 (`scripts/_cc_find_concepts.py`) — V9.0 핵심 ②
- 묘사에 나온 개념 중 지금 소스 폴더에 없는 것을 골라 `X = {"개념": ([검색어들], [제목 필수 단어], 받을 개수)}` 로 적고 실행한다(크리에이티브 커먼즈 필터, 한국 채널 제외). 저장 이름 `source/<개념>__<id>.mp4`. 후보 목록은 `_search/cc_cands3.json`(기존 cc_cands.json 덮어쓰지 않게).
  - BYD 편에 쓴 개념: phonenav·sms·taxi·carnav·manual·tailgate·money·showroom·usedcar·highway·touchkey·seatbelt·bodyshop·port·letter·cluster·update·rentcar.
- 받은 뒤 **반드시 `_strips.py`(src_info 등록 + 6칸 시트) → 시트 눈 확인 → `ban.json` 정리**. 실제로 걸러진 것: 광고 글자 영상(카오디오 판매), 휴대폰 화면 녹화·튜토리얼(문자·업데이트 검색 결과 대부분), 얼굴 인터뷰(정비소 홍보), 불난 매장, 수상 택시, 효과음 영상(화면 정지), 중국어 자막 박힌 견인차 홍보, 공장 포스터·자막.
- 좋았던 것: 내비 지도 화면(carnav aNSfc6Fnvsw), 손가락으로 차 화면 누르기(carnav 0Y3B5Z1Htdg·touchkey oAFgp6DMBOY), 디지털 계기판(cluster 2편), 지폐 세기, 자동차 운반선 하역(port VWY47ijvMkA), 픽업 테일게이트, 정비소·도장 부스, 한국 번호판 흰 아반떼(taxi DjUAV65ZkyM).
- ban 에 넣는 이름은 **실제 파일명과 대조**(없는 이름 출력)한다. 얼굴·글자가 일부 구간에만 있으면 ban 대신 `range`(앞뒤 비율)나 `badwin`(초 구간).

## 3. CLIP 맞춤 배정 (`_clip_index.py` → `_match_assign.py` → `_match_sheet.py`) — V9.0 핵심 ③
1. `python _clip_index.py` : source/*.mp4 를 1초마다 CLIP(ViT-B-32 laion2b, open_clip, CPU) 임베딩 → `_search/clipemb/<stem>.npy`. 이미 있는 건 건너뛴다(새 소스 받은 뒤 다시 돌리면 새 것만). 170편 ≈ 십여 분.
2. `python _match_assign.py` : 장면마다 **모든 소스·모든 1초 구간**을 묘사 글과 비교해 가장 닮은 구간을 고른다 → `_plan.json`(footage·motion 장면 모두) + `_match_report.txt`(장면별 1~4위).
   - 제외: ban·badwin·range 밖·소스 앞뒤 끝·움직임 작은 구간(정지 방지)·**얼굴/말하는 사람/큰 글자·로고/검은 화면/군중/글자 포스터가 묘사보다 더 닮은 구간**·이미 쓴 구간(±1초)·**바로 앞뒤 장면과 같은 소스**. 후보가 없으면 조건을 두 단계 풀어 다시 찾는다.
   - 같은 소스를 많이 쓸수록 조금씩 감점(골고루 쓰기).
   - `_only_for.json` : `{"hyundai_ev": [16]}` — **다른 브랜드 차 소스는 그 브랜드를 말하는 장면에만**(BYD 문장에 기아 EV9·EV3 가 나오던 문제).
   - `_first.json` : 화면이 드문 장면(메뉴·키보드·내비·계기판·트렁크)을 **먼저 배정**해 좋은 구간을 일반 장면에 빼앗기지 않게.
3. `TAG=v1 python _match_sheet.py` : 장면 번호+대본+배정 화면(가운데 프레임)을 30개씩 시트로 → `_check/match_<TAG>_NN.jpg`. **파일 이름을 매번 바꿔서(TAG) 만든다** — 같은 이름으로 덮어쓰면 이미지 보기가 옛 그림을 보여 줄 수 있다.
   - 시트 읽는 법: **글줄 바로 아래 그림이 그 장면**이다(한 줄씩 밀려 읽는 실수를 했었다 — 헷갈리면 `ffmpeg -ss` 로 그 장면 한 장만 뽑아 확인).
4. 시트를 보며 고친다: 묘사 글 바꾸기 / 나쁜 소스 ban·badwin / 브랜드 제한 / 먼저 배정 목록. 다시 2→3. 보통 4~6번 돌면 끝난다.
5. facescan 루프(`python _facescan2.py` → `_match_assign.py` 다시, FACES 0 또는 지폐 초상화 같은 오검출만 남을 때까지). 기본 python 에 cv2 있음(E:/asr_venv 엔 없음).
6. `_motion_nodes.json` 의 span 카드 `bg_items` 를 새 배정으로 갱신: 각 `at` 장면의 `[src, int(start)]`.

## 4. 목소리 = 구글 TTS Charon (2026-12-20 사용자 확정, 모든 세션 공통)
- `python _google_tts.py [--only 3,5]` : scenes.json 문장을 `_vox/kn.py` + `_kn_extra.json` 으로 한글 읽기 변환 후 `팡피디-V3.0-영상제작-자동화(정보,뉴스,이슈)-유튜브업로드/scripts/site_tts.py --kind issue --voice Charon` 을 4병렬 호출. 143문장 몇 분. 그래픽카드 안 쓰니 다른 세션 녹음을 기다릴 필요 없음.
- 자막(narration)은 원문 그대로, 보내는 글만 한글 읽기. `PANGLINK_MEMBER_KEY`(pmk_…) 는 채팅·로그에 절대 출력하지 않는다. 429·500 은 다시 시도.

## 5. 렌더·조립 (V8.0 과 같음, 함정 포함)
- 배정을 바꾼 뒤에는 **`mv final.mp4 _old_xxx/; rm -rf footage _asm media/span; rm -f media/*_motion*.mp4`** 후 `bash _run_noassign.sh`(assign 단계 없는 판 — `_plan.json` 을 그대로 씀). `build.py render` 는 footage 가 있으면 다시 안 만든다.
- `_run_noassign.sh` 안의 TEMP 경로(`/e/tmp_<영상>`)는 프로젝트마다 바꾼다.
- 순서: motion_nodes check → trim_tail → build render → motion_nodes apply → render_motion_iso(모든 모션 id) → fix_black_head → `_comment_cards.py` → wb_audio → sfx_calm → gemini_bgm_mix 0.04 → motion_nodes cut → assemble → freeze_gate.
- 빈 모션 파일(10KB 미만) 있으면 모션 전부 지우고 재렌더. 정지 0곳 될 때까지 bg_items·badwin 조정.

## 6. V8.0 에서 그대로 가져온 규칙 (요약)
- **뉴스풍 댓글 카드**(`_comment_cards.py`): 실제 수집 댓글, 빨간 "● 실시간 국민 반응", 아바타·@아이디·공감수·형광펜. 비하 표현 댓글 제외, 반대 의견 댓글도 하나.
- **인포그래픽 카드**: bignum·spec·timeline, 멀티항목 카드는 `_motion_nodes.json` 필수(span·at·bg_items). bignum 은 날짜에 안 씀.
- **기본값**: 배경음악 승인곡 4곡 4% · 화면·설명란 출처 표기 금지 · 정지 0곳 · 얼굴 0 · 자막 한 줄 · 썸네일 직접 합성(`_thumb_make.py`) · 팡드라이브 일부공개(`V7.0 자동차 롱폼/scripts/youtube_upload.py OUT --channel 팡드라이브`, 설명.txt 섹션 [제목][설명][타임라인][해시태그][태그], thumbnail.jpg 자동) · 유튜브 영상 삭제 금지 · 타임라인은 `_asm/subs.ass` 의 챕터 시작 시각으로.
- 소스 공유: 다른 프로젝트 source 를 정션으로(PowerShell `New-Item -ItemType Junction`, 경로 공백 때문에 mklink 실패). 정션이면 새로 받은 소스도 그 원본 폴더에 쌓인다.
- 사용자 말 "자유주행"=자율주행, "FST"=FSD(음성 입력).
- 사용자에게 보이는 글·진행·요약은 **전부 한국어**.

## 7. scripts/ (프로젝트 폴더로 복사해 쓴다)
| 파일 | 하는 일 |
|---|---|
| `_clip_index.py` | 소스 1초마다 CLIP 임베딩 |
| `_match_assign.py` | 문장 묘사 ↔ 소스 구간 맞춤 배정 → `_plan.json` |
| `_match_sheet.py` | 대본+배정 화면 검수 시트 (`TAG=` 로 이름 바꿈) |
| `_scene_visual_example.json` / `_only_for_example.json` / `_first_example.json` | BYD 편 예시 |
| `_cc_find_concepts.py` | 개념별 CC 소스 검색·다운로드 (`--list` 는 후보만) — 프로젝트의 `_search/` 에 두고 실행 |
| `_google_tts.py` | 구글 Charon 일괄 녹음 |
| `_run_noassign.sh` | 배정 없이 렌더·조립 (TEMP 경로 수정) |
| `_assign_clean.py` | (V8.0 옛 방식, 주제별 묶음 배정 — V9.0 에선 쓰지 않음, 참고용) |
| `_comment_cards.py` · `_facescan2.py` · `_dl_extra.py` · `_thumb_make_example.py` · `make_scenes_example.py` · `_run_clean.sh` | V8.0 과 같음 |

## 브랜드 관문 (2026-12-20 BYD 편 사용자 지적 "BYD가 나와야 되는데 왜 토요타가 나와?")
- CLIP 은 차 브랜드를 구분하지 못한다. "매장에 진열된 새 차" 같은 일반 묘사로는 토요타 매장·벤츠 정비소·현대 아반떼가 1위로 뽑힌다.
- 주제 브랜드(BYD 등)의 차·매장·판매·주행을 말하는 장면은 묘사에 브랜드를 넣고 **그 브랜드 소스(`byd__`)로만** 배정한다(`_match_reassign.py`: `TARGETS=5,13 PREFIX=byd__ python _match_reassign.py`, 다른 장면은 그대로 둠).
- 매장·중고차·정비소·견인·택시처럼 일반 개념으로 받은 소스는 다른 브랜드 로고가 크게 보이기 쉽다 → 배정 뒤 이런 소스가 쓰인 장면을 **모두** 한가운데 프레임 격자로 뽑아 로고(토요타·벤츠·현대·BMW·닷지)와 박힌 글자를 확인하고, 걸린 소스는 ban 후 재배정.
- **필수 실행**: 배정 직후·렌더 전에 `PREFIX=byd__ python _brand_sheet.py` → `_check/brand_*.jpg` 전 장 확인(앞·가운데·끝 3프레임). 다른 브랜드 0곳이 될 때까지 렌더·업로드 금지. 완성본 96컷 검수에서도 로고를 따로 본다.
- 목록 카드 `bg_items` 는 재배정 뒤 `at` 장면의 새 배정으로 다시 채운다.
- 브랜드 시트에서 함께 걸러야 하는 것(BYD 편에서 실제로 나온 것): 항구 영상의 벤츠 하차, 견인·택시 영상의 현대 아반떼·닷지·BMW, 정비소의 벤츠 로고, 내비 화면의 BMW 'ConnectedDrive' 글자, 구간 끝에 나오는 쌍용 핸들 로고, 충전기 회사 로고·인도 정부 글자, 공장 영상 구석 워터마크, 돈 영상 'Download Link' 띠, BYD 광고 속 중국어·스페인어 자막. **구간 앞·가운데·끝 3프레임을 모두 볼 것**(가운데 한 장만 보면 끝에 나오는 로고를 놓친다).
- 재배정한 장면은 새 화면을 다시 시트로 확인한다(대체 화면에 또 다른 로고·자막이 나오는 일이 잦다).

## 소스 1회 사용 · 나라별 공식 광고 · 실제 자료 캡처 (2026-12-20 BYD 편 사용자 지시)
사용자 말: "같은 소스 영상 한 번 이상 사용하지 말고, 애매한 소스 영상들은 BYD 공식 광고 영상들 각 나라마다 언어로 검색해서 다운받아서 사용", "사진이 멈춰져… 로고도 안 보이고 무슨 차인지 모르겠어. 이런 사진은 사용하지 말고 웬만하면 BYD 차량 공식 광고를 넣어", "대본에 맞는 자료를 너가 찾아가지고 캡처해서 넣어야지", "BYD 코리아 공식 홈페이지 가서 확인하면 되잖아".
1. **소스 한 편 = 한 장면**: `_match_assign.py` 기본 `MAXUSE=1`(모자라면 단계적으로만 완화, 보고 시 몇 곳 완화됐는지 밝힐 것). 같은 항공 도로 영상 9번 같은 반복 금지.
2. **나라별 공식 광고**: `scripts/_brand_ads_find.py`(프로젝트 `_search/` 에 복사) — 한국·일본·중국·영미·호주·스페인어·포르투갈어·독일·프랑스·이탈리아·북유럽·튀르키예·태국·인도네시아/말레이·베트남/필리핀·중동·인도 말로 검색, **채널 이름에 브랜드가 든 공식 채널만**, 15~240초, 리뷰·시승·비교 제외 → `source/bydad__<id>.mp4`. 받은 뒤 `_strips.py`(src_info 등록)·`_clip_index.py`. 다른 브랜드 편이면 Q·BRAND 정규식만 바꾼다.
   - 배정 때 `bydad__` 에 가산점(`ADBONUS=0.04`), `_brand_only.json`(차·매장·화면·실내·주행 등 '애매한' 장면) 은 브랜드 소스만.
   - **사진 슬라이드(정지 사진에 줌만 넣은 영상)·차종 모를 사진 소스 금지**: 브랜드 시트에서 보이면 ban(예: byd__Mfkr0QKd2cc).
3. **실제 자료 캡처 카드**(`scripts/_evidence_cards.py`, 설정 `_evidence.json`): 대본이 '설명서에 ~라고 나와 있다', '리콜', '업데이트 기록', '앱 문구', '리뷰' 처럼 **확인 가능한 자료**를 말하면 실사 대신 그 자료를 캡처해 넣는다.
   - 먼저 **브랜드 한국 공식 홈페이지**(BYD = https://www.bydauto.kr : 리콜 정보 조회·사용자 매뉴얼 PDF `/static/file/manual/BYD_<차종>_Owners_manual_<연식>.pdf`·OTA 업데이트·뉴스)를 playwright 로 열어 캡처, 매뉴얼은 PyMuPDF `search_for` 로 문구 좌표를 찾아 형광펜 좌표로 쓴다.
   - 공식 앱 리뷰(구글 플레이 '리뷰 모두 보기')는 실제 이용자 글 캡처 가능 — **아이디·프로필 사진은 blur 로 모자이크**.
   - 공식 자료에 없고 방송사 그래픽에만 있는 화면(예: 앱 한글 오역)은 방송 화면을 쓰지 말고, 보도로 확인된 **문구만 그대로** 앱 모양으로 재현(`_evid_app_mock_example.py`) + 태그에 '보도된 문구 재현' 표기. 확인 안 된 칸·문구는 만들지 않는다.
   - 카드 화면: 캡처를 흐리게 깐 배경 + 그림자 카드 + 빨간 태그 + 형광펜이 왼→오로 그어지고 천천히 다가감(정지 0). `_run_noassign.sh` 에서 `_comment_cards.py` 다음에 실행.
4. **공식 광고의 광고 문구·다른 나라 말 자막·인물 얼굴**: 광고는 브랜드는 맞지만 큰 글자("SOON FROM BYD", 독일어 가격, 태국어·베트남어 자막)와 모델 얼굴이 많다 → 배정 전에 `scripts/_textface_mask.py`(RapidOCR + YuNet, 1초마다)로 `_search/tfmask.json` 을 만들고, `_match_assign.py` 가 큰 글자·얼굴 있는 초를 아예 피한다. 'BYD' 로고 글자와 아주 작은 면책 문구는 허용. 그래도 시트에서 보이면 ban/badwin.
5. **같은 광고를 다른 나라 채널이 다시 올린 것 = 같은 소스**: id 만 다르고 화면이 같은 광고가 많다(BYD 편 143장면 중 9쌍이 연달아 같은 화면). `scripts/_dup_groups.py` 로 `_search/dupgroup.json`(1초 CLIP 임베딩 cos≥0.93 인 초가 짧은 쪽의 40% 이상이면 한 묶음)을 만들고, `_match_assign.py` 는 MAXUSE 를 **묶음 단위**로 센다. 같은 캠페인 다른 편집본은 못 잡을 수 있으니 시트에서 보이면 dupgroup.json 에 손으로 합친다.
6. **광고량**: 143장면 1회 사용 + 글자·얼굴 마스크면 공식 광고 약 330편이 필요했다(150편일 땐 26곳 중복). 처음부터 `byd_ads_find.py 320` 으로 넉넉히 받는다.
7. **검수 반복**: 시트는 처음 한 번 전체(`PREFIX=zzz`), ban 뒤에는 `SINCE=<직전 plan 백업> PREFIX=zzz python _brand_sheet.py` 로 **바뀐 장면만** 본다. 바뀐 장면 0 문제 될 때까지 반복 후 렌더. 광고 속 얼굴(사진작가 무리·운전자 옆얼굴·발표회 군중)·다른 브랜드(람보르기니·테슬라 공장·도요타 코롤라 정비소)·차 없는 화면(커피·음식·과녁·표지판)이 마스크를 빠져나온다.
8. **ban 이름 오타 주의**: 유튜브 id 의 대문자 I 와 소문자 l 을 눈으로 옮기면 틀린다(BYD 편에서 3개 틀려 금지가 안 먹음) → ban 에 넣은 뒤 `source/` 에 실제 파일이 있는지 꼭 확인.

## 유튜브 카테고리 = 자동차 (2026-12-22 사용자 지시)
- 업로드할 때 카테고리는 항상 **자동차·교통(id 2)** 으로 올린다. `V7.0 자동차 롱폼/scripts/youtube_upload.py` 의 `--category` 기본값을 `2` 로 바꿔 두었으니 따로 옵션을 주지 않아도 된다(24·25 로 덮어쓰지 말 것).
- 이미 올린 영상의 카테고리가 다르면 YouTube Studio 에서 바꾸거나 API `videos.update` 로 categoryId 2 로 고친다.

## 전달력 규칙 — 전체 화면 설명 그래픽·원화·용어 뜻 (2026-12-29 사용자 지시, 독일 FSD 편)
사용자 말: "영상 소스만 나오니까 전달력이 없어. 전체 화면을 하이퍼프레임스나 리모션이나 코드로 만들어서 넣어", "FSD가 무슨 뜻이고 TAD는 무슨 뜻인지 전체 화면으로 설명해 주는 게 좋겠지", "월 99유로가 한국 돈으로 얼마인지 알려줘야지", "독일 FSD 영상에 자전거 영상이 나오면 말이 안 되잖아", "썸네일은 코덱스 시켜서 만들어서 같이 올려라".
1. **설명하는 문장은 전체 화면 그래픽, 장면을 보여 주는 문장만 실사**. 숫자·날짜·표결·절차·비교·이름 변경·조건·원리는 영상 소스를 깔지 않고 코드로 만든 전체 화면 그래픽으로 보여 준다. 전체 장면의 약 40% 이상(독일 편 74장면 중 32장면). 그래픽만 길게 이어지지 않게 사이사이에 주제와 맞는 주행 영상을 넣는다.
2. **약자·낯선 말은 처음 나올 때 뜻을 화면과 말로 모두 설명**. 예: FSD = Full Self-Driving = 완전 자율주행, TAD = Tesla Assisted Driving = 테슬라 주행 보조, RDW = 네덜란드 차량 승인 기관, 관보 = 유럽연합의 공식 신문. 이름이 바뀐 이야기는 옛 이름과 새 이름을 나란히 놓고 옛 뜻에 줄을 긋는다.
3. **외국 돈은 항상 원화도 함께** 말과 화면에 넣는다(제작일 환율 조회, 화면에 환율 날짜 표기). 예: 월 99유로 → 약 14만 원.
4. **영상 주제와 상관없는 풍경 금지**. 자전거 주차장, 운하 배, 단풍 숲, 설산, 행인 거리처럼 나라만 맞는 화면은 쓰지 않는다. 자동차 편의 실사는 그 차(테슬라 FSD 주행)·그 나라 도로만. 완성본을 2초 간격 격자로 보고 "이 화면만 봐도 이 영상 주제인가?" 를 장면마다 확인한다.
5. **썸네일은 코덱스로** 만들어 영상과 함께 올린다: `thumb_codex/_prompt.txt` + `ref_*.jpg` → `bash _thumb_codex.sh` → 글자·사실 눈 확인. 예시 `scripts/_thumb_codex_prompt_example.txt`.

만드는 법
- `_gfx.js` 의 `S = {장면번호: (t, T, c) => SVG}` 에 장면마다 새로 그린다(t = 초, T = 장면 길이, c = 문장 조각이 시작되는 시각 배열). 파일에 든 32장면은 독일 편 예시이니 번호와 내용을 새 대본에 맞게 바꾼다. 달력·반원 좌석 표결·원그래프·속도계·단계 카드·연표·켜짐 스위치·두 이름 비교 등을 가져다 쓸 수 있다.
- 순서: `python _gfx.py times`(조각 시각 확인, 틀리면 `_gfx_times.json` 에 `{"37":[0,2.56,…]}` 로 지정) → `python _gfx.py sheet`(장면마다 두 장, `_check/gfx/`) → 겹친 글자 고치기 → `python _gfx.py render`(4개 동시) → `_run_noassign.sh` 가 조립 직전에 `_gfx_apply.py` 로 연결.
- 디자인: 연한 배경 + 파랑(#2563EB) 강조, 경고만 빨강, 프리텐다드, 글자 40px 이상, 자막 자리(아래쪽 y 900 밑)는 비운다. 배경 점이 계속 흘러 정지 판정이 안 난다.
- **문장을 고칠 때는 `make_scenes.py`·`scenes_tts.json`·`scenes.json`·`scenes_script.json` 네 곳을 모두** 바꾸고 그 문장만 `_google_tts.py --only` 로 다시 녹음한다. `scenes_tts.json` 을 빼먹으면 렌더가 옛 문장으로 되돌린다.
- **그래픽 배경은 흐르는 빛 띠(`bands(t)`) 필수**: 글자가 다 나온 뒤 배경까지 멈추면 정지 검사에 걸린다(독일 편 39곳 → 빛 띠를 넣고 0곳).
- **키 방식 그래픽(대만 편, 권장)**: `_gfx_keyed.py`(→ 프로젝트에 `_gfx.py` 로 복사) + `_gfx_lib.js`(공용 도우미) + `_gfx_keyed_example.js`(→ `_gfx.js`). scenes_script.json 장면마다 `"gfx":"키"` 를 적으면 그 그래픽이 들어간다. 파란 챕터 화면도 빛 띠를 진하게(초당 150px) 해야 정지 검사를 통과한다.
- **조립 전 확인**: `sfx_calm/*.wav` 가 있는지(없으면 이전 편에서 복사). 완성본이 없는데 "정지 0곳" 으로 보이던 문제는 `_run_noassign.sh` 에서 막았다.
- **지명 확인**: "타이베이 도로" 같은 장면은 표지판을 읽어 실제 그 지역인지 확인한다(가오슝 영상이 타이베이 장면에 들어갈 뻔함).
