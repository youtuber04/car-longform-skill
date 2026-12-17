# 소스 영상 수급 — 키워드 → 번역 → 다운로드 (Claude 자동)

후보를 사용자에게 고르라고 내밀지 않는다. **Claude 가 키워드를 영어로 번역해 직접 검색·다운로드·삽입**한다.
`scripts/source_videos.py`(yt-dlp)가 실제 다운로드를 담당한다.

## 플랫폼 우선순위
1순위 **YouTube** → 2순위 **TikTok** → 3순위 **Instagram** → 4순위 **Facebook**.
앞 순위에서 목표 개수(5~11)를 못 채우면 스크립트가 자동으로 다음 순위로 내려간다.

## 롱폼 + 숏폼 모두
쇼츠(숏폼)도 받는다. 길이로 거르지 않고(너무 긴 것만 `--max-sec`, 기본 40분 제한) 롱폼·숏폼을 섞어 받는다.
세로 숏폼은 이후 `prepare_footage.py` 가 1920×1080 으로 가운데를 잘라 쓴다.

## 1단계 — 키워드 영어 번역 (Claude)
검색이 잘 되게 **보편적인 영어 구**로. 한국 고유명사만 넣지 말고 korea/korean + 핵심어 + reaction/foreigner/world 로 넓힌다.
- "외국인 반응 한국 라면" → `korean ramen foreigner reaction`
- "한국 양궁 세계 제패" → `korea archery world champion`
- "해외에서 난리난 한국 화장품" → `korean skincare viral overseas`

## 2단계 — 다운로드
```bash
python "SKILL_DIR/scripts/source_videos.py" "OUT" --query "<영어 키워드>" --count 8
```
옵션:
- `--count N` : 목표 개수(5~11 로 보정, 기본 8)
- `--only youtube` : 한 플랫폼만
- `--max-sec 1800` : 최대 길이(초)
- `--cookies-from-browser firefox` : TikTok/IG/FB 는 로그인 세션이 필요할 때가 많다 → 파이어폭스 로그인 후 사용
  (YouTube 는 보통 쿠키 없이 됨. 스크립트는 비유튜브 단계에서 지정이 없으면 chrome 쿠키를 자동 시도한다.)
- `--list` : 다운로드 없이 후보만 출력 → Claude 가 제목·길이를 보고 관련 있는 것만 고른다(권장 첫 단계)
- `--url <링크>` (여러 번) : 꼭 넣을 영상(타겟 영상·고른 후보). 먼저 받고 개수에 포함
- `--must korea,korean,gukbap` : 검색 결과 중 제목에 이 단어가 하나라도 있는 것만 받기

동작 메모(실제로 겪은 것):
- 이 PC 는 ffmpeg 가 PATH 에 없다 → 스크립트가 `--ffmpeg-location` 을 넘긴다(안 넘기면 영상·음성이 합쳐지지 않고
  `.f137.mp4`/`.f251.webm` 으로 남는다).
- 영상 트랙만 받는다(소리는 어차피 버림). 남은 스트림 조각에서 실제 영상 트랙이 있는 파일만 골라 쓴다.
- 받을 때마다 downloaded.json 을 저장 → 중간에 끊겨도 다시 실행하면 이어 받는다.
- 특정 포맷이 유튜브 속도 제한(초당 수 KB)에 걸릴 때가 있다 → 끊고 재실행(코덱 무관 최고 화질로 받는다).

결과:
- `OUT/source/<platform>_<id>.mp4` (예: `youtube_abc123.mp4`, `tiktok_99887.mp4`)
- `OUT/source/downloaded.json` — `{query, count, priority, videos:[{platform,id,title,duration,form,file,url}]}`

## 3단계 — 내용 파악 (watch 스킬 + 컨택트시트)
받은 영상이 무슨 내용인지 `watch` 스킬(자막)로 확인한다. 이게 대본의 **사실 근거**다.
키워드와 무관하거나 출처가 불분명한 영상은 근거로 쓰지 않는다.
장면 위치는 `python "SKILL_DIR/scripts/contact_sheet.py" "OUT"` → `OUT/sheets/*.jpg`(칸 번호 i = 시작 + i×간격 초,
옆 .txt 에 칸별 시각표). 편집본은 ffmpeg 컷 감지(`select='gt(scene,0.32)',showinfo`)로 컷 경계를 함께 본다.
정확한 시각 몇 개만 확인할 땐 `ffmpeg -ss <초> -i src -frames:v 1` 로 뽑아 한 장에 모은다.

## 4단계 — 컷 정리·배정 (prepare_footage.py)
받은 파일에서 장면 구간을 골라 map.json 을 만든다:
`{"clip": {"src": "OUT/source/youtube_xxx.mp4", "start": 초, "dur": 초, "crop": "nosub"|"bottom"|[x,y,w,h], "blur": [[x,y,w,h]]}}`
(문자열 값 `{"clip": "경로"}` 도 된다 = 앞 90초). 그리고:
```bash
python "SKILL_DIR/scripts/prepare_footage.py" "OUT" --map map.json
```
→ H.264 1080p 30fps **무음** mp4(`OUT/footage/<clip>.mp4`)로 변환 + 같은 클립을 쓰는 씬들에
  TTS 길이만큼 구간을 이어 `src`/`start_sec` 자동 배정. TTS 를 다시 만들었으면 `--map` 없이 재실행해 배정만 갱신.

## 외국어 글자 blur (선택)
소스 영상에 외국어 캡션/워터마크가 박혀 있으면:
```bash
python "SKILL_DIR/scripts/blur_text.py" "OUT/footage/03.mp4" "OUT/footage/03_clean.mp4" --start 2 --dur 6
```
→ clean 파일을 src 로. (한글 자막은 Remotion 이 위에 얹으므로 영향 없음)

## 중단 조건
로그인/2단계 인증/캡차/봇차단으로 다운로드가 전부 막히면 자동 진행하지 말고 멈추고 사용자에게 알린다.
받은 영상이 5개 미만이면 키워드를 더 보편적으로 바꿔 재실행한다.

## 오디오·출처
- 소스 원본 소리는 prepare_footage 가 **무음**으로 변환한다. 최종 영상엔 TTS 만 들린다.
- 저작권/출처: 공개된 영상을 참고·재구성한다. 사실 근거로 쓴 소스 링크는 `OUT/설명.txt` 출처에 적는다.
