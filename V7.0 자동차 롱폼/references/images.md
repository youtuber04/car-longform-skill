# V2.1 — 소스 반복 금지 & 이미지 수급·생성

사용자 지시(2026-10-25): **최종영상에서 소스영상이 반복되면 시청자가 이탈한다. 절대 반복 금지.**
소스가 모자라면 아래 순서로 채우고, 그래도 없으면 이미지를 쓰거나(느린 켄번스) 생성한다.

## 반복 금지 원칙
- 모든 씬은 **서로 다른 클립 또는 같은 클립의 겹치지 않는 다른 구간**을 쓴다.
- **같은 클립을 연속 씬에 붙이지 않는다**(가장 티나는 반복). 같은 클립은 영상 전체에서 **3회 이하** 권장, 쓰더라도 멀리 떨어뜨리고 구간을 다르게.
- 같은 그림(같은 구간)이 두 번 나오면 안 된다 → `prepare_footage.py` 배정 뒤 **반드시** `footage_variety.py` 로 점검(연속반복·과다사용·구간겹침). 경고가 있으면 렌더 전에 고친다.

## 소스가 부족할 때 — 에스컬레이션 (위에서부터, 사용자 지시 2026-10-26)
**순서: 실사 추가 다운로드 → 받은 영상의 차량 프레임 캡처(켄번스) → 공식 캡처·이미지 생성(실사 톤 또는 2D 일러스트).** SKILL.md 의 모든 항목(소스·문장-화면 매칭·소스 반복·화면 품질)이 이 순서를 따른다. **Blender 는 일절 쓰지 않는다(사용자 지시 2026-10-28 — 차가 안 나오는 추상 3D 영상은 자막과 관계없어 보임).**
1. **실사 추가 다운로드**: 영어 키워드·브랜드 공식 채널에서 장면을 더 받는다(한국 유튜버 영상 금지 — 공식 채널·해외 유튜버만). 영어로 부족하면 현지 언어(일본어·중국어·러시아어·프랑스어·스페인어·포르투갈어·독일어), 그래도 부족하면 다른 해외 플랫폼(빌리빌리·니코니코·IG·FB·틱톡·레딧). 드론·주행·디테일 등 **다른 앵글**을 노린다.
2. **받은 영상에서 차량 프레임 캡처**: 그 차가 또렷한 프레임을 뽑아 `still_motion.py` 켄번스로 움직이게 해 footage 로 쓴다(같은 소스 반복 규칙은 그대로 센다). ~~Blender 영상 제작~~ — **금지(사용자 지시 2026-10-28).**
3. **공식 캡처·이미지 생성**: 제조사 공식 사이트의 제품 사진·사양 페이지·보도자료 이미지를 캡처(built-in 브라우저 `mcp__Claude_Browser__*`), 해외 이미지 검색, 그래도 없으면 `gen_image.py`(kie.ai `gpt-image-2-5-flare-text-to-image`) 생성. 생성은 **두 스타일** 중 장면에 맞는 걸 쓴다(`--style`):
   - **`photo`(기본)** — 실제 차·공장·도로처럼 실사 다큐 톤. 실사 소스를 못 받은 '실제로 존재하는 장면'에.
   - **`illust`(2D 일러스트)** — 모던 2D 플랫 일러스트(사용자 지시 2026-10-26). **소스가 부족하거나, 추상·개념 문장(플랫폼 구조·배터리 셀·시장 비교·연표·원리 설명 등 실사가 없거나 안 어울리는 장면)에** 깔끔한 2D 그림을 만들어 소스로 쓴다. 실사가 있으면 실사 우선 — 일러스트는 실사가 없거나 개념 설명이 더 잘 맞을 때.
   OUT/캡처/ 는 캡처, 생성물은 OUT/stills/ 에 모은다. 로고·워터마크가 큰 건 피하고 실존 인물·글자·로고 금지(자동 부가). **이미지는 반드시 아래 켄번스로 움직이게**(photo·illust 공통).

   ```bash
   python "SKILL_DIR/scripts/gen_image.py" "OUT" --name platform_diagram --style illust \
     --prompt "cutaway concept of an electric car skateboard platform, flat battery pack under the floor, front and rear motors, blue and gray palette, side view"
   python "SKILL_DIR/scripts/still_motion.py" "OUT" --img stills/platform_diagram.png --clip plat_illust --dur 4.5 --move zoom_in
   ```
   - illust 를 여러 장면에 쓰면 **같은 팔레트·톤**을 유지해 한 영상 안에서 스타일이 통일되게(프롬프트에 같은 색·룩을 넣는다). 그래도 **같은 이미지를 반복하지 않는다**(장면마다 다른 그림 생성, move/구간도 다르게).

## 이미지를 영상에 넣는 법 — 느린 켄번스(또는 고정)
쓰는 이미지(캡처·구글·생성)는 **멈춘 사진 금지**. 약간의 확대·축소·좌우·상하 이동을 **천천히** 준다. 필요하면 애니메이션 없이 고정도 가능.
```bash
# 이미지 → footage/<clip>.mp4 (그 씬 TTS 길이만큼). scenes.json 은 media.type=footage, clip=<clip> 로 참조.
python "SKILL_DIR/scripts/still_motion.py" "OUT" --img 캡처/site1.jpg --clip hyundai_site --dur 4.0 --move zoom_in
python "SKILL_DIR/scripts/still_motion.py" "OUT" --img stills/plant.png --clip plant --dur 5.0 --move pan_r
python "SKILL_DIR/scripts/still_motion.py" "OUT" --img 캡처/spec.png --clip spec --dur 3.0 --move static   # 표·사양은 고정이 나을 때
```
- `--move`: zoom_in(기본)·zoom_out·pan_l·pan_r·pan_u·pan_d·static. `--zoom` 1.08~1.14(느리게). 결과는 1920x1080 30fps 무음 → 기존 footage 파이프라인에 그대로.
- 여러 씬이 같은 이미지를 쓰면 **move/zoom/구간을 다르게** 해 반복처럼 보이지 않게(또는 다른 이미지로).

## 이미지 생성 API — kie.ai gpt-image-2-5-flare-text-to-image
`gen_image.py` 가 `engines/kie_client.py` 로 아래 흐름을 자동 처리한다(키: 스킬 폴더 `.env.local` 의 `KIE_API_KEY`). 직접 호출이 필요할 때 참고:

- 생성: `POST https://api.kie.ai/api/v1/jobs/createTask`  (헤더 `Authorization: Bearer <KIE_API_KEY>`, `Content-Type: application/json`)
  ```json
  {"model":"gpt-image-2-5-flare-text-to-image",
   "input":{"prompt":"<장면 묘사, 영어>","aspect_ratio":"16:9","resolution":"2K","background":"auto"}}
  ```
  응답 `data.taskId`.
- 조회: `GET https://api.kie.ai/api/v1/jobs/recordInfo?taskId=<taskId>` → `data.state` 가 `waiting`/`success`/`fail`.
  성공 시 `data.resultJson` = `{"resultUrls":["https://.../xxx.png"]}` 에서 이미지 URL.
- input 필드: `prompt`(필수, 최대 20000자) / `aspect_ratio`(auto·1:1·3:2·2:3·**16:9**·9:16·4:3·3:4·21:9 등; 27:16·16:27·9:8·8:9 는 1K만) / `resolution`(1K·2K·4K, 기본 1K) / `background`(transparent·opaque·auto, 1K일 때만).
- 에러코드: 401 키오류 · 402 잔액부족 · 422 파라미터 · 429 레이트리밋 · 500 서버. (402 면 사용자에게 크레딧 안내 — [[flow-credit-exhausted-looks-like-broken-click]] 교훈: 무반응이면 잔액부터.)
- 프롬프트 가이드: 실사 다큐 톤, 글자·로고·워터마크·UI 없음, 실존 인물 금지(가상·멀리·뒷모습·실루엣). `gen_image.py` 가 이 조건을 프롬프트 끝에 자동으로 붙인다.
