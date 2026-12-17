# 국뽕영상ai자동화 — 설치 안내

키워드 → 영어 번역 → 유튜브/틱톡/인스타/페북 소스 영상 다운로드 → 대본 → TTS →
실사 컷 편집 + 푸티지 위 HyperFrames 모션그래픽 오버레이 → Remotion 영상.
Windows + Claude Code(데스크톱 앱 또는 CLI) 기준. **AI 사진/영상 생성 없음.**

## 1. 스킬 넣기
`국뽕영상ai자동화` 폴더를 아래 위치에 둔다.
```
C:\Users\<사용자명>\.claude\skills\국뽕영상ai자동화\
```
Claude Code 를 다시 열면 `/국뽕영상ai자동화` 로 실행된다.

## 2. 필요한 프로그램
| 항목 | 용도 | 설치 |
|---|---|---|
| Python 3.10+ | 다운로드·대본·TTS·푸티지 처리 | python.org |
| yt-dlp | 유튜브/틱톡/IG/FB 소스 영상 다운로드 | `pip install yt-dlp` (또는 `python -m yt_dlp` 로 동작) |
| Node.js 22+ | Remotion·HyperFrames | nodejs.org |
| ffmpeg | 영상 변환·길이 측정 | gyan.dev ffmpeg 빌드를 `C:\Users\<사용자명>\ffmpeg\` 에 풀거나 PATH 등록 |
| 크롬(로그인) | TikTok/Instagram/Facebook 다운로드 쿠키 | `--cookies-from-browser firefox` 로 사용 |

## 3. 한 번만 하는 설정
```bash
# (1) Remotion 라이브러리 (스킬 폴더의 remotion 안에서)
cd "%USERPROFILE%\.claude\skills\국뽕영상ai자동화\remotion"
npm install

# (2) HyperFrames 플러그인 (모션그래픽)
claude plugin marketplace add heygen-com/hyperframes
claude plugin install hyperframes@hyperframes

# (3) 파이썬 패키지 (소스 다운로드 + 자막 싱크·글자 가리기)
pip install yt-dlp vosk rapidocr_onnxruntime opencv-python-headless
```

**(4) 한국어 음성인식 모델 (자막 단어 싱크용, 약 80MB 압축)**
- https://alphacephei.com/vosk/models 에서 `vosk-model-small-ko-0.22.zip` 다운로드
- 풀어서 `assets\vosk\vosk-model-small-ko-0.22\` 폴더가 되게 둔다.
- 없으면 자막 타이밍을 글자 수 비례로 추정한다(카라오케 강조가 음성과 조금 어긋날 수 있음).

**(5) kie.ai API 키 (TTS)**
- 스킬 폴더의 `.env.example` 을 `.env` 로 복사하고 `KIE_API_KEY=` 에 본인 키를 넣는다.
- 키는 채팅에 붙여넣지 말 것. (AI 이미지/영상은 안 쓰므로 크레딧은 TTS 에만 소모)

**(6) 소스 다운로드 로그인 (TikTok/Instagram/Facebook)**
- 유튜브는 보통 로그인 없이 받아진다.
- 틱톡/인스타/페북까지 내려가면 크롬에 로그인해 두고 `--cookies-from-browser firefox` 로 재시도한다.

## 3-1. 유튜브 업로드 준비 (자동 업로드를 쓸 때, 한 번만)
영상이 완성되면 내 채널에 일부 공개로 올리는 기능(PHASE 7). 채널 연결은 본인이 직접 한다.
1. https://console.cloud.google.com 에서 새 프로젝트를 만들고 **YouTube Data API v3** 를 '사용 설정'.
2. 'API 및 서비스 → OAuth 동의 화면'을 외부(테스트)로 만들고, 테스트 사용자에 **내 채널의 구글 계정**을 추가.
3. '사용자 인증 정보 → OAuth 클라이언트 ID → 데스크톱 앱'을 만들고 JSON 을 내려받아
   `스킬폴더\youtube\client_secret.json` 으로 저장.
4. `pip install google-api-python-client google-auth-oauthlib`
5. 처음 업로드할 때 브라우저가 열리면 채널 계정으로 로그인해 '허용' → `youtube\token.json` 이 저장되고 다음부터는 자동.
- 검수(audit) 안 받은 프로젝트는 업로드 영상이 **비공개로 고정**된다. 일부 공개로 바로 올리려면 Google 에
  YouTube API 검수를 신청하거나, 올라간 뒤 스튜디오에서 일부 공개로 바꾼다.
- 하루 업로드 할당량(기본 10,000 단위, 업로드 1회 ≈ 1,600)이 있어 하루 약 6개까지.
- `youtube\` 폴더(토큰·비밀값)는 다른 사람에게 주지 말 것.

## 4. 자기 PC 에 맞게 고칠 곳
- `SKILL.md` 의 `OUT` 경로(`.../클로드 폴더/국뽕영상자동화/output/...`)를 원하는 작업 폴더로.
- `scripts/engines/kie_client.py` 는 `.env` 를 스킬 폴더·현재 폴더·`~/.claude/.env` 순으로 찾는다(위 5번이면 충분).

## 5. 실행
```
/국뽕영상ai자동화 외국인이 극찬한 한국 길거리 음식  영상길이 10분, 5번
```
스킬이 영상 길이·소스 개수·모션그래픽 비율(1~8번)·목소리(12개 샘플)를 묻고,
키워드를 영어로 번역해 소스 영상을 받은 뒤 진행도(%)를 보여주며 끝까지 만든다.

## 비용
- kie.ai 크레딧: **TTS 만** (AI 이미지/영상 생성 없음)
- 소스 다운로드·Remotion·HyperFrames 렌더는 내 PC 에서 무료

## 제외된 것 (재배포 불가·용량)
- `remotion/node_modules` → 3-(1) 에서 설치
- `remotion/public` 의 이전 영상 소재 → 영상마다 새로 만들어짐
- `assets/vosk` 음성인식 모델 → 3-(4) 에서 다운로드
