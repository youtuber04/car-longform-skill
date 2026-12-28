---
name: V8.0 자동차 이슈분석 롱폼
description: 팡피디 V8.0 — 자동차·전기차 이슈/정책/판매 분석 롱폼(8~10분). V7.0 자동차 롱폼 파이프라인을 베이스로(무거운 스크립트는 V7.0 스킬 참조), 2026-12 「현대 2년약속·배터리 구독제·현대차 판매량 하락」 3편에서 확립한 방식을 담았다. 핵심 = ① 유튜브 링크/주제 → 사실조사(WebSearch+yt-dlp 자막·댓글) → 정정표(사용자 수치 교정, 예상은 '제 견해/예상')로 바로 제작 ② 실제 국민 댓글을 뉴스풍 카드로(빨간 '실시간 국민 반응' 태그·아바타·@아이디·공감수·형광펜) 장면에 덮어씀 ③ 정책·판매·숫자는 인포그래픽 카드(bignum·spec·timeline) 중심 ④ 소스의 중국어 워터마크·CGI·텍스트·얼굴을 '깨끗한 클립 화이트리스트 배정 + facescan 루프'로 전수 제거 ⑤ 목소리 = 구글 TTS Charon(돈벌자 서버 site_tts.py) 1.13배속·배경음악 4곡 4%·정지 0곳·화면 출처표기 금지·미리보기 승인 후 팡드라이브 일부공개(카테고리 자동차 2번) ⑥ 인터뷰 분석 모드(원본 인터뷰 음성을 전화 인터뷰 화면으로 짧게 인용 → 제 견해 반복). "V8.0 자동차 이슈분석 롱폼", "이슈분석 롱폼", "판매량 분석 영상", "정책 이슈 영상", "/V8.0" 요청에 쓴다. 사용자에게 보이는 글은 한국어만.
---

# 팡피디 V8.0 자동차 이슈·분석 롱폼

> **베이스는 「V7.0 자동차 롱폼」스킬**이다. make_scenes→TTS→build(assign/render)→모션카드→조립 등 **무거운 파이프라인 스크립트는 V7.0 스킬 폴더(`~/.claude/skills/V7.0 자동차 롱폼/scripts`)를 그대로 쓴다.** V8.0 은 그 위에 ① 뉴스풍 댓글 카드 ② 인포그래픽 중심 ③ 깨끗한 클립 관리(화이트리스트+facescan) ④ 정정표 제작을 더한 판이다. V8.0 스크립트는 이 스킬의 `scripts/`(아래)와 프로젝트 폴더에 복사해 쓴다.
> 확립 사례(2026-12): 현대 2년약속 댓글영상 `TvsIP3ywOx0`, 배터리 구독제 `xeMP4kVv4WQ`, 현대차 판매량 하락(이 스킬 확립). 작업 폴더 `팡피디영상제작/output/<YYYYMMDD>_<제목>`.

## 0. 제작 순서 (사용자 확정)
1. **주제/링크 받기** → 타겟 영상이 있으면 yt-dlp 로 자막·댓글을 받는다.
   - 자막: `python -m yt_dlp --skip-download --write-auto-subs --sub-langs "ko.*" --cookies-from-browser firefox -o "sub_%(id)s" <url>` → vtt 평문화.
   - 댓글: `python -m yt_dlp --skip-download --write-comments --extractor-args "youtube:comment_sort=top;max_comments=200,all,80,10" -o "cmt_%(id)s" <url>` → `cmt_*.info.json` 의 like_count 상위 추출. (봇차단에도 댓글은 받아짐. 영상/자막은 firefox 쿠키 필요.)
2. **사실 조사**: WebSearch(extended)로 숫자·날짜·판매량·정책을 교차 확인. 확인 못 한 숫자는 쓰지 않는다.
3. **정정표 보고 후 바로 제작**(소주제 승인 안 묻는다 — 사용자 지시): 사용자가 말한 수치 중 실측과 다른 것은 표로 짚고 실측으로, **예상·주장은 "제 견해로는/제 예상으로는"** 으로. (예: 사용자 "-52%·-80%" → 실측 "-15.6%" + "제 예상"). 타겟이 한국 유튜버여도 화면은 쓰지 않고 자막·댓글만 참고.
4. 대본(`make_scenes.py`, 예시 `scripts/make_scenes_example.py`) → **구글 Charon TTS(`scripts/_google_tts.py`) → 1.13배속(`scripts/_speed_audio.py`)** → 배정 → 렌더 → 모션·댓글 카드 → 효과음·BGM → 조립 → 정지검사 → 미리보기 승인 → 업로드.

## 1. 대본 (make_scenes.py)
- `add(문장, 화면, 주제키)` — 화면: `F()` 실사 / `M(kind, **vars)` 모션 / `CM(author, likes, text, hi, subj)` **댓글 카드**.
- 길이: 8분 ≈ 공백 뺀 2,800자, 10분 ≈ 3,500자(@6.25 추정이 실측과 거의 일치). 문장 46자 이하.
- 훅은 주제 핵심을 바로(예: "5년 내도 배터리는 내 것이 아닙니다", "가장 많이 팔린 차가 더 이상 현대차가 아닙니다"). 특정 후킹 클립을 사용자가 지정하면 `_nat.json after:0` 로 맨 앞(원본 소리+우리 자막).
- 결론은 '제 견해'로 + 마지막 댓글 카드로 여운.
- 저장: `--write` 로 scenes.json·scenes_script.json. `comments` 딕셔너리(sid→{author,likes,text,hi,subj})도 함께 저장된다.

## 2. 뉴스풍 댓글 카드 (`scripts/_comment_cards.py`) — V8.0 핵심
- 실제 수집 댓글을 **유튜브 댓글 모양 카드**로 그려 해당 장면 `footage/sNNN.mp4` 를 덮어쓴다. PIL 로 흰 카드(그림자) + 빨간 **"● 실시간 국민 반응"** 태그 + 색 아바타(이니셜) + `@아이디 · 공감 많은 댓글` + 본문(형광펜 노랑으로 `hi` 구간 강조) + 엄지척 아이콘·공감수·답글. 배경 = 그 장면 실사 블러+드리프트(정지 방지: brightness −0.13·crop `104*sin(t/1.5)`·카드 float).
- **실행 시점**: build render 뒤·조립 전(`_run_clean.sh` 에 포함). scenes_script.json 의 `comments` 를 읽어 그 sid 만 덮어쓴다.
- 함정: footage/sNNN 이 '이미 카드'면 안 됨(재렌더 때 원본 실사 먼저 복구). 긴 댓글은 카드가 세로로 길어지니 1080 안에 드는지 확인.

## 3. 인포그래픽 카드 중심 (정책·판매·숫자)
- 정책·분석 영상은 모션 비율을 높여(0.15~0.2) **bignum(큰 숫자)·spec(표)·timeline(연표)** 카드로 숫자를 보여 준다. 예: `M("bignum", value="15.6", unit="% 감소", label="...")`, `M("spec", title="성적표", rows=[["국내","-15.6%"],...])`, `M("timeline", title="월 판매", items=[["5월","8,762대"],...])`.
- **멀티항목 카드(spec/timeline/list ≥2항목)는 `_motion_nodes.json` 필수**: `{"17":{"span":[17,18,19],"at":["17:0","17:0","18:0","19:0"]}}` — 항목 수만큼 `at`(그 항목을 말하는 "장면:조각"), span 은 설명이 끝날 장면까지. `motion_nodes.py check` 가 관문.
- bignum 은 날짜에 쓰지 않는다(0부터 세어 올라감). 그래프 숫자는 카드 밖으로 넘기지 않는다.

## 4. 깨끗한 클립 관리 — V8.0 핵심 (소스가 더럽거나 삭제됐을 때)
팡피디 소스 풀에는 **중국어 워터마크(中期视频)·CGI 렌더·영어 텍스트 슬라이드·발표자/승객 얼굴**이 많이 섞여 있다. 아래 3단으로 전수 제거한다.
1. **검증된 깨끗한 클립 화이트리스트 배정**(`scripts/_assign_clean.py`): `build assign` 은 짧은 topic 클립에서 미배정·반복을 낸다 → 대신 **주제→소스 prefix MAP** 으로 풀을 만들고 `build.pick_window` 로 좋은(움직임 큰) 구간을 뽑아 배정한다. MAP 예: `hyundai→[avante,tucson,hyundai,kia_ev9]`, `korea_tesla/fsd/evdrive→[tesla,fsd]`, `money→[money,avante,tesla]`. 이웃 장면과 안 겹치게, 짧은 클립은 윈도 순환·속도 보정. 모션 배경도 깨끗한 클립으로.
2. **facescan 루프**(`scripts/_facescan2.py`, YuNet, `E:/asr_venv/Scripts/python.exe` 로 실행): 배정된 각 장면 구간의 얼굴을 검출해 `_search/ban.json` 의 `badwin` 에 넣는다 → 얼굴 걸린 장면만 `badwin` 피해 재배정·재렌더 → **FACES 0 될 때까지 반복**. 얼굴 많은 클립은 아예 `ban` 에 추가.
3. **소스 부족·삭제 대비**: ① 다른 프로젝트의 **살아있는 source 폴더를 정션**해 재사용(예: `20261129_현대차민심_테슬라시력/source` 에 avante·fsd·tesla·tucson·hyundai·kia_ev9). 그 프로젝트의 `_search/ban.json·src_info.json·clip.json` 도 복사. ② `scripts/_dl_extra.py` 로 CC 필터 추가 다운(firefox 쿠키 `--cookies-from-browser firefox`, 봇차단 주의 — 하루 많이 받으면 막힘). 받은 뒤 **반드시 격자로 눈 확인**(워터마크·텍스트·그린스크린·검정·얼굴 제거).
- ⚠ 소스는 완성·업로드 후 삭제될 수 있다(delete-sources-after-final) → 중국FSD source 는 비어 있을 수 있으니 항상 존재 확인 후 정션.

## 5. 조립 (V7.0 파이프라인 + V8.0 배정) — `scripts/_run_clean.sh`
순서: `motion_nodes.py check` → `trim_tail.py` → **`_assign_clean.py`**(build assign 대신) → `build.py render` → `render_motion_iso.py --only <모든 모션 id>` → `fix_black_head.py` → **`_comment_cards.py`** → `wb_audio`→`sfx_calm`→`gemini_bgm_mix --volume 0.04` → `motion_nodes.py apply`·`cut` → `rm -rf _asm` → `assemble_ffmpeg.py` → `freeze_gate.py final.mp4`.
**조립 함정(반드시 지킬 것):**
- `build.py assign`(또는 `_assign_clean.py`)을 빠뜨리면 `_plan.json` 없어 render 실패.
- 모션은 **항상 전체 id 를 `render_motion_iso --only` 로** 렌더(재실행 때 `_redo_motion.txt` 만 믿으면 챕터 카드가 통째로 빠져 조립 멈춤).
- **빈 모션 파일(media/NN_motion.mp4 0바이트, 특히 span 카드 13/17/35)이 간헐 발생** → assemble 이 그 파일 인코딩에서 멈춘다. 조립 전 `for f in media/*_motion.mp4; do [ $(stat -c%s $f) -lt 10000 ] && echo 빈; done` 로 점검, 있으면 **모션 전부 삭제 후 재렌더**.
- span 카드 바꾸면 **`media/span/<카드>_*.mp4` 캐시 + scenes.json 의 그 하위 장면 `media.src`** 가 옛 조각을 가리킨다 → 둘 다 지우고/되돌리고 재조립.
- 조립 뒤 footage 교체하면 `rm -rf _asm` 후 재조립(캐시가 옛 화면 재사용).
- `media/NN_motion.h264.mp4` 인코딩 에러는 그 장면이 span 조각을 쓰면 무해(span/NN_* 가 유효하면).
- 완성본 시각이 footage 보다 오래면 **재조립이 안 된 것**(옛 영상) — assemble 이 중간에 죽었는지 확인.
- **`build.py render` 는 `footage/sNNN.mp4`·`mbg_NNN.mp4` 가 이미 있으면 다시 만들지 않는다**(2026-12-17 덴마크 보험 편: facescan·ban 으로 재배정을 3번 돌렸는데 화면이 그대로였음). 재배정한 뒤에는 반드시 `rm -rf footage _asm media/span; rm -f media/*_motion*.mp4` 후 렌더. 몇 장면만 바꿀 땐 `_plan.json` 을 직접 고치고 그 장면 footage 만 지운 뒤, assign 줄을 뺀 `_run_noassign.sh` 로 돌린다(assign 을 다시 돌리면 다른 장면까지 바뀌는데 옛 footage 가 그대로 쓰인다).
- facescan(YuNet)은 **옆얼굴·작은 얼굴을 놓친다** → 완성본을 96컷 격자로 눈 확인(정장 인물 스톡 `docs__SDAIwSIXdX0`, 화면 위 영어·중국어 자막 박힌 `fsd__8JVRjMYJryw` 는 ban).
- 새로 받은 `source_extra/` 소스는 `_strips.py`(source 만 봄)를 `source_extra` 로 바꿔 돌려 `src_info.json` 에 등록해야 배정된다. 도시·서류 화면은 CLIP(차 판별) 점수를 넣지 말 것(차가 없어 전부 탈락). `build.py`·`_facescan2.py` 는 source 에 없으면 source_extra 를 보게 고쳐 쓴다. 모션 배경은 공용 render_motion_iso 가 source 만 공유하므로 source 클립만 배정.
- 이전 프로젝트에서 `_run_clean.sh` 를 복사하면 그 영상 전용 단계(`_pins.py` 등)와 TEMP 경로가 섞여 있다 → 복사 후 확인.

## 6. 기본값 (다른 지시 없으면)
- **목소리 = 구글 TTS Charon, 1.13배속**(2026-12-20 모든 세션 공통 지시 + 2026-12-23 배속 확정). `scripts/_google_tts.py` 를 프로젝트에 복사해 실행 → 돈벌자 서버 `/api/tts`(site_tts.py, 연결 값 PANGLINK_MEMBER_KEY 는 `클로드 폴더/팡피디 V6.2 쿠팡…/.env` — 출력 금지)가 Charon 으로 만든 mp3 를 44.1kHz 모노 wav 로. 숫자·영어는 kn() 한글 읽기로 바꿔 보내고 자막은 원문(읽기 사전 `_kn_extra.json`). 그래픽카드를 안 써서 다른 세션 녹음을 기다릴 필요 없음(67문장 몇 분). 녹음 뒤 **`python _speed_audio.py . --speed 1.13`**(원본은 audio/_orig, 인터뷰 음성 nat_* 는 그대로) → 그 다음 배정·조립. (예전 VoxCPM2 my_voice 는 쓰지 않음)
- **업로드 카테고리 = 자동차(2번)**: `youtube_upload.py ... --category 2` 를 항상 명시(2026-12-22 지시).
- **배경음악 = 승인곡 4곡·볼륨 4%**(기본 ON, no_bgm 금지). `gemini_bgm_mix.py --volume 0.04`.
- **화면 오른쪽 위 '출처 @아이디' 표시 금지**(2026-11-29 폐지). 설명란에도 출처 금지.
- **정지 0곳**(freeze_gate 3관문). 얼굴 0(facescan). 자막 한 줄.
- 렌더 TEMP=`E:\tmp_<영상>`. C: 15GB+ 확인.
- **★ 썸네일 = 코덱스에게 시켜서 만든다(2026-12-29 사용자 지시 "썸네일은 너가 코덱스 시켜서 올려야 된다")** — Claude 가 직접 PIL 합성 금지·kie API 금지.
  1) 참고 사진 준비: 주제 화면 프레임(footage/sNNN.mp4, 자막 없는 것) 1~2장(예: 칼럼 원문 카드 + FSD 주행).
  2) `python scripts/thumb_codex.py <OUT>/_thumb_codex --ref a.jpg --ref b.jpg --top "빨간 띠 문구" --small "작은 회색 한 줄" --big1 "큰 1줄(흰)" --big2 "큰 2줄(노랑)" --scene "장면 설명"` → 코덱스(ChatGPT 계정, `AppData/Local/OpenAI/Codex/bin/<해시>/codex.exe` 최신 것 자동 탐색)가 샘플 양식(V7.0 assets/thumbnail_sample/sample_style_1.png) 그대로 1장 생성(약 1~2분) → `thumb_codex.png`.
  3) **Claude 가 눈으로 확인**: 한글 오탈자·사람 얼굴·엉뚱한 로고 → 틀리면 다시 시킨다.
  4) 업로드 때 `--thumbnail` 로 넣거나, 이미 올린 영상은 `python scripts/thumb_codex.py --set <영상ID> <썸네일> --channel 팡드라이브`(2MB 넘는 png 는 자동 jpg 변환).
  - 확립: 김필수 칼럼 반박 0Uu1YR8wMxU(코덱스 77초, 문구 3줄 정확). `_thumb_make.py` 직접 합성은 코덱스가 계속 실패할 때만 마지막 수단.
- **미리보기 승인 후 업로드**: 휴대폰용 먼저 보내고 사용자가 "업로드/올려" 하면 `youtube_upload.py --channel 팡드라이브 --category 2`(일부공개, **카테고리 = 자동차(2번)** — 2026-12-22 사용자 지시, 업로드 도구 기본값도 2). 유튜브 영상 삭제 금지. 타임라인은 type3d 챕터 시작 시각으로 다시 계산.
- 사용자에게 보이는 글·진행·요약은 **전부 한국어**.
- 완성 후 메모리에 프로젝트 기록(업로드 id·교훈).

## 7. 인터뷰 분석 모드 (2026-12-23 박용진 부위원장 인터뷰 편에서 확립)
- **소주제·견해를 먼저 보여 주고 사용자 승인 뒤 제작**(인터뷰 분석은 예외로 승인 받음). 원본 인터뷰(방송사 유튜브)를 `yt-dlp -x` 로 음성만 받고, `scripts/_words.py`(faster-whisper large-v3 단어 시각, asr_venv)로 인용 구간을 단어 경계에서 자른다.
- `make_scenes.py` 의 `NAT = {키: (시작초, 끝초, [[클립기준 시작, 끝, 실제 발언 자막], ...])}` + `add(..., nat="키")` → `--write` 가 `_nat.json`(after=그 문장 id, 후킹은 after 0)·`_nat_ko.json`(받아쓰기 교정한 실제 발언 자막)을 만든다 → V7.0 `test_sound_breaks.py` 가 음성·화면을 받아 끼움(먼저 `mkdir footage`). 예시 `scripts/make_scenes_interview_example.py`.
- **화면은 방송 화면 대신 전화 인터뷰 카드**: 검은 배경 + 가운데 인물 사진 + 이름·직함. **사진 출처는 화면에도 설명란에도 절대 넣지 않는다(2026-12-23 사용자 지시)** → 출처 표시가 필요 없는 **CC0·퍼블릭 도메인만** 쓴다(CC BY·BY-SA 는 출처 의무라 사용 금지). 찾는 법: 위키데이터 인물 항목(P373 공용 분류) → `Category:<분류>` 파일 목록 → 파일마다 extmetadata `LicenseShortName`·`AttributionRequired=false` 확인. 사진이 없으면 CC0 영상에서 정면 얼굴 프레임을 뽑아 원형으로 자른다(예: 박용진 = `File:Martial law park.webm` CC0, 3/12 지점 프레임). `_phone_cards.py --crop x0,y0,x1,y1` 로 얼굴 가운데 맞춤 + 아래 음성 파형(ffmpeg showwaves) → `footage/nat_NN.mp4` 를 덮어쓴다(`scripts/_phone_cards.py`, 길이는 원래 nat 영상과 같게).
- 인용은 한 번에 5~25초, 영상 화면은 쓰지 않는다. 직함·권한은 사실대로(전직 의원이면 '부위원장', 승인 권한 기관 명시). 사용자 견해 문구는 최대한 그대로, 단 **틀린 사실(연도·직함·선거 일정·근거 없는 숫자)만 고치고 단정은 '제 견해로는'** — 고친 곳은 사용자에게 표로 알린다.
- 외부 서비스(위키미디어 API 등) 요청 머리글에 사용자 이메일을 넣지 않는다(자동 권한 검사가 막음).


## 8. 칼럼·기사 반박 모드 (2026-12-29 김필수 칼럼 반박 0Uu1YR8wMxU 에서 확립)
- **칼럼 내용을 말하는 장면 = 칼럼 원문 카드**: 흰 종이 + 검은 글씨 + 핵심 구절 노란 형광펜(쓸기 애니메이션), 맨 위 '칼럼 원문' 빨간 태그 · 매체 · 연재명 · 날짜 · 제목. 인용문은 원문 그대로(… 생략만, 오탈자도 그대로).
- **반박하는 장면 = HyperFrames 모션 카드**(남색 배경): `reb`(주장 빨간 취소선 → 사실 크게, 노란 강조) · `stat`(숫자 올라감) · `list`(틀린 근거 정리, 장면마다 한 줄씩 지움).
- **드론·서류·도시 화면 금지**: 남은 일반 장면 subj 는 tesla/fsd/eu/us 만(make_scenes 에서 docs·gov·kr·factory·cn → tesla/fsd 로 바꿈), 표(spec)·숫자(bignum) 모션도 반박 카드로 대체.
- 도구: `scripts/_hf_cards.py` + 프로젝트의 `_hf_cards.json`(예: `scripts/_hf_cards_example.json`; type col|reb|stat|list, scenes = 연속 장면 = 한 번 렌더 후 장면별로 잘라 덮어씀). `_run_clean.sh`/`_run_noassign.sh` 의 `_comment_cards.py` 다음 줄에 `python _hf_cards.py "$PWD"` 추가.
- **정지 방지 필수**: 카드에 흐르는 격자 배경(backgroundPosition 이동) + 종이 좌우 이동·확대. 확대만 넣으면 정지 87곳(YDIF<1.2).
- 렌더 크롬 = `뉴스영상자동화ai/remotion/.../chrome-headless-shell.exe`(HYPERFRAMES_BROWSER_PATH), 폰트 = Pretendard(_hf/assets/fonts 로 자동 복사).
