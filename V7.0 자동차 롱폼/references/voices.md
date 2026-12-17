# TTS 보이스 (Gemini TTS, kie.ai)

`google/gemini-3-8-flash-lite-tts` 의 프리셋 보이스 중 뉴스 내레이션에 어울리는 12종.
`voice_samples.py` 가 이 목록으로 샘플을 만들고, 사용자가 귀로 듣고 고른다.

| 라벨 | 보이스 | 추천 성별 | 음색 메모 |
|---|---|---|---|
| M1 | Charon | 남 | 차분·신뢰감, 정통 앵커 톤 (기본 추천) |
| M2 | Puck   | 남 | 밝고 경쾌, 생동감 |
| M3 | Fenrir | 남 | 낮고 묵직, 다큐 내레이션 |
| M4 | Orus   | 남 | 또렷·단단, 리포트 |
| M5 | Enceladus | 남 | 부드러운 저음, 차분 |
| M6 | Iapetus | 남 | 중립적·안정적 |
| F1 | Kore   | 여 | 또렷·단정, 뉴스 앵커 톤 (기본 추천) |
| F2 | Aoede  | 여 | 밝고 선명 |
| F3 | Leda   | 여 | 젊고 경쾌 |
| F4 | Callirrhoe | 여 | 따뜻·부드러움 |
| F5 | Despina | 여 | 차분·내레이션 |
| F6 | Sulafat | 여 | 풍부·안정적 |

> 성별/음색은 일반적 분류일 뿐 고정값은 아니다. 최종은 샘플을 들어보고 결정.
> 다른 보이스도 써보고 싶으면 `--voices 이름1,이름2` 로 임의 지정 가능.
> (Gemini TTS 전체 보이스 예: Zephyr, Autonoe, Umbriel, Algieba, Algenib,
>  Rasalgethi, Achernar, Gacrux, Pulcherrima, Achird, Schedar, Alnilam 등)

## 사용
```bash
python "SKILL_DIR/scripts/voice_samples.py" "OUT/_voice_samples"
```
→ `M1_Charon.wav ... F6_Sulafat.wav` 12개 생성 → 전부 SendUserFile 로 전달 →
사용자가 고른 보이스명(예: `Charon`)을 scenes.json 의 `"voice"` 와 TTS `--voice` 에 사용.
