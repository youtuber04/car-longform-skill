---
name: V8.0 자동차 이슈분석 롱폼
description: 팡피디 V8.0 — 자동차·전기차 이슈/정책/판매 분석 롱폼(8~10분). V7.0 자동차 롱폼 파이프라인을 베이스로(무거운 스크립트는 V7.0 스킬 참조), 2026-12 「현대 2년약속·배터리 구독제·현대차 판매량 하락」 3편에서 확립한 방식을 담았다. 핵심 = ① 유튜브 링크/주제 → 사실조사(WebSearch+yt-dlp 자막·댓글) → 정정표(사용자 수치 교정, 예상은 '제 견해/예상')로 바로 제작 ② 실제 국민 댓글을 뉴스풍 카드로(빨간 '실시간 국민 반응' 태그·아바타·@아이디·공감수·형광펜) 장면에 덮어씀 ③ 정책·판매·숫자는 인포그래픽 카드(bignum·spec·timeline) 중심 ④ 소스의 중국어 워터마크·CGI·텍스트·얼굴을 '깨끗한 클립 화이트리스트 배정 + facescan 루프'로 전수 제거 ⑤ 내 목소리 VoxCPM2(my_voice)·배경음악 4곡 4%·정지 0곳·화면 출처표기 금지·미리보기 승인 후 팡드라이브 일부공개. "V8.0 자동차 이슈분석 롱폼", "이슈분석 롱폼", "판매량 분석 영상", "정책 이슈 영상", "/V8.0" 요청에 쓴다. 사용자에게 보이는 글은 한국어만.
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
4. 대본(`make_scenes.py`, 예시 `scripts/make_scenes_example.py`) → VoxCPM2 TTS(my_voice) → 배정 → 렌더 → 모션·댓글 카드 → 효과음·BGM → 조립 → 정지검사 → 미리보기 승인 → 업로드.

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
- **목소리 = 내 VoxCPM2**(`_vox/vox_tts.py`, REF=my_voice.wav, kie 금지). 읽기 사전 `_kn_extra.json`.
- **배경음악 = 승인곡 4곡·볼륨 4%**(기본 ON, no_bgm 금지). `gemini_bgm_mix.py --volume 0.04`.
- **화면 오른쪽 위 '출처 @아이디' 표시 금지**(2026-11-29 폐지). 설명란에도 출처 금지.
- **정지 0곳**(freeze_gate 3관문). 얼굴 0(facescan). 자막 한 줄.
- 렌더 TEMP=`E:\tmp_<영상>`. C: 15GB+ 확인.
- 썸네일 직접 합성(`_thumb_make.py`, 예시 scripts): 실차/주제 프레임 + 빨간 사선 배너 + 거대 글자(흰+빨강 그라데이션) + 실제 댓글/숫자 인셋.
- **미리보기 승인 후 업로드**: 휴대폰용 먼저 보내고 사용자가 "업로드/올려" 하면 `youtube_upload.py --channel 팡드라이브`(일부공개). 유튜브 영상 삭제 금지. 타임라인은 type3d 챕터 시작 시각으로 다시 계산.
- 사용자에게 보이는 글·진행·요약은 **전부 한국어**.
- 완성 후 메모리에 프로젝트 기록(업로드 id·교훈).
