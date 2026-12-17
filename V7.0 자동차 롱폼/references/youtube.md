# PHASE 7 (V2.0) — 유튜브 자동 업로드 (일부공개, Claude in Chrome)

V2.0에서 추가/교체된 단계. PHASE 4.9 까지 완성·정리된 **롱폼 정보/뉴스/이슈 영상(16:9)** 을 유튜브에
**일부공개(Unlisted)로 자동 업로드**한다. 썸네일은 스킬이 만든 3장(GPT Image 2.5 Sunburst, 2026-10-26부터) 중 가장 강한 1장을 자동 선정해 커스텀 썸네일로 올린다.

업로드는 **OAuth API(youtube_upload.py)가 아니라 로그인된 실제 크롬에서 Claude in Chrome 확장**으로 한다
(사용자 지시 2026-10-24). 사용자가 직접 유튜브에 로그인해 둔 세션을 그대로 쓰므로 비밀번호·2단계 인증을 Claude 가 입력하지 않는다.
(API 업로드가 필요하면 V1.0 의 youtube_upload.py 도 그대로 남아 있다 — 기본은 Claude in Chrome.)

## 전제 조건 (사용자가 준비)

- 사용자가 **크롬에서 유튜브에 로그인**해 둔다. 비밀번호 입력은 Claude 가 하지 않는다.
- **Claude in Chrome 확장프로그램**이 이 세션에 연결돼 있다(`mcp__claude-in-chrome__*` 도구). built-in 브라우저 아님.
- 올릴 유튜브 채널이 선택돼 있어야 한다(여러 채널이면 의도한 채널로).

전제가 안 되면 **업로드 단계만 건너뛰고**, 영상·썸네일·TXT·youtube_upload.json 은 그대로 둔 뒤
"크롬 로그인 / 확장 연결 후 다시 업로드"를 한국어로 안내한다. 추측으로 성공 처리하지 않는다.

## 자동 실행 원칙 (V2.0 설정: 완전 자동)

- 영상이 완성되면 **묻지 않고 바로** 일부공개로 올린다(사용자 지시: "완성되면 자동으로 일부공개 바로 업로드").
- 단, 유튜브가 **로그인 만료·CAPTCHA·"로봇이 아닙니다" 확인**을 띄우면 Claude 가 풀 수 없으므로 그 지점에서 멈추고 사용자에게 한국어로 알린다(이 부분만 사용자 손이 필요).
- **저작권 경고(Content ID)**가 뜨면 내용을 사용자에게 보고하고 자동 게시를 멈춘다(사용자 판단).
- 처음 1회는 업로드 폼 구조가 맞는지 `read_page`/`find` 로 확인하며 신중히 진행하고, 이후엔 같은 흐름을 재사용한다.

## 메타·썸네일 준비 (업로드 직전, 과금·네트워크 없음)

```powershell
python "<SKILL_DIR>/scripts/youtube_prepare.py" "<OUT 완성 폴더>"
# 여러 영상 한 번에: 상위 폴더를 넘기면 하위 완성 폴더를 모두 처리
```

생성되는 `OUT/youtube_upload.json` 에 업로드에 쓸 값이 들어간다:
`video_path`(완성본영상의 마스터링 MP4, _휴대폰용 제외), `title`, `description`(설명 끝에 해시태그 자동 추가, **롱폼이라 #Shorts 는 안 붙임**),
`tags`/`tags_text`(검색 태그 30개), `best_thumbnail`(자동 선정된 썸네일 절대경로), `best_thumbnail_index`,
`visibility: unlisted`, `made_for_kids: false`, `status`, `youtube_url`.

썸네일 선정 기준: 선명도(Laplacian 분산 0.6) + 명암 대비(0.4) × 밝기 보정. 선정 후 **Claude 가 3장(썸네일_1~3.jpg)을 눈으로 비교**해
주제가 가장 잘 드러나고 후킹이 강한 장면이 뽑혔는지 확인하고, 명백히 더 나은 장면이 있으면 `best_thumbnail` 을 그 JPG 경로로 바꾼다.

## 업로드 절차 (Claude in Chrome)

도구가 deferred 면 한 번의 ToolSearch 로 필요한 도구를 모두 로드한다:
`select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__file_upload,mcp__claude-in-chrome__tabs_create_mcp`

유튜브 UI 는 한국어·동적이라 좌표를 외우지 말고 `read_page`/`find` 로 역할·텍스트(아래 라벨)로 요소를 찾는다.

1. `navigate` → `https://studio.youtube.com`. 로그인/채널 선택 화면이면 멈추고 사용자에게 알린다(로그인은 사용자 몫).
2. **만들기** → **동영상 업로드** (영문 UI 면 Create → Upload videos). 업로드 다이얼로그가 뜬다.
3. **파일 선택**: `file_upload` 도구로 `video_path`(완성본 MP4)를 업로드 input 에 넣는다. 파일 선택 버튼/드롭존을 `find` 로 찾는다.
4. 업로드·처리 진행 중 **세부정보** 폼을 채운다:
   - **제목**: `title` 로 교체(파일명 자동입력을 지운 뒤 입력, 100자 이내).
   - **설명**: `description` 전체 붙여넣기(요약·타임라인·출처·해시태그 포함).
   - **미리보기 이미지(썸네일)**: "파일 업로드"로 `best_thumbnail`(JPG)을 `file_upload` 로 지정.
     (채널 전화번호 인증이 안 됐으면 맞춤 썸네일이 거절될 수 있다 → 그 경우 사용자에게 알리고 썸네일만 건너뛴다.)
   - **시청자층**: **"아니요, 아동용이 아닙니다"** 선택(made_for_kids=false).
   - **태그**(선택): "자세히 보기"를 펼쳐 **태그** 칸에 `tags_text`(30개) 입력. 칸이 없으면 생략.
5. **다음**을 눌러 동영상 요소·검토 단계를 통과한다. **저작권 경고**가 뜨면 내용을 사용자에게 보고하고 자동 게시를 멈춘다.
6. **공개 상태**: **일부공개(Unlisted)** 선택. (공개/비공개 아님.)
7. **저장/게시**를 눌러 업로드를 마친다. 처리가 끝나면 공유 링크(`https://youtu.be/...`)를 확보한다.

## 업로드 후 기록

- `OUT/youtube_upload.json` 을 갱신한다: `status: "uploaded"`, `youtube_url: "<링크>"`, `uploaded_at: "<ISO 시각>"`.
- 결과를 한 줄로 보고(한국어): `제목 | 일부공개 | https://youtu.be/...`.
- 완료 후 사용자에게 업로드된 영상 링크를 제공한다.

## 재개(사용량 한도·중단 복구)

- 재개 시 각 `youtube_upload.json.status` 를 먼저 읽어 **`uploaded` 인 영상은 다시 올리지 않는다**(중복 업로드 금지).
- `pending`·`error` 인 것만 이어서 올린다. 영상·썸네일은 이미 있으니 재생성하지 않는다.

## 안전·한계

- 업로드는 외부 게시 행위다. V2.0 은 사용자가 "완성되면 자동 일부공개 업로드"로 설정했으므로 영상마다 다시 묻지 않지만,
  저작권 경고·CAPTCHA·로그인 만료 등 사람이 판단/조작해야 하는 상황에서는 멈추고 사실대로 보고한다.
- 비밀번호·2단계 인증 코드는 Claude 가 입력하지 않는다.
- 유튜브가 업로드 화면 구조를 바꾸면 `read_page` 로 다시 요소를 찾아 맞춘다(좌표 하드코딩 금지).
