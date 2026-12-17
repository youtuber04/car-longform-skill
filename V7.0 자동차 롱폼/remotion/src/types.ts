// 영상 전체를 기술하는 데이터 구조. build_props.py 가 이 모양의 props.json 을 만든다.
// 사용자는 props.json(또는 Studio 우측 패널)에서 값만 바꾸면 영상이 바뀐다.

export type Motion =
  | "kenburns_in"   // 사진이 서서히 확대 (인트로 AI 사진 기본)
  | "kenburns_out"  // 서서히 축소
  | "zoom_in"       // 푸티지 살짝 당김
  | "zoom_out"
  | "pan_left"
  | "pan_right"
  | "none";

export type Media = {
  // ai_image/image = 정지 사진(Ken Burns), footage/ai_video = 영상 클립
  // motion = HyperFrames 로 렌더한 모션그래픽 mp4(차트·숫자 카운터·키네틱 타이포). 영상처럼 재생
  type: "ai_image" | "image" | "footage" | "ai_video" | "motion";
  src: string;          // public 기준 경로. 예: "media/01.png"
  motion?: Motion;
  startFrom?: number;   // 영상 클립을 몇 프레임부터 쓸지(footage 전용)
  rate?: number;        // 재생 배율(<1 = 슬로모). 클립이 씬보다 짧을 때 prepare_footage 가 정함
};

export type Word = {text: string; start: number; end: number}; // 초, 씬 내부 기준

export type CardPos =
  | "top-left" | "top-right" | "top-center"
  | "center" | "bottom-left" | "bottom-right";

export type Card = {
  type: "stat" | "title" | "lower_third";
  label?: string;       // stat: 작은 윗줄 (예: "형제가 못 만난 시간")
  value?: string;       // stat: 큰 강조값 (예: "27년")
  sub?: string;         // stat: 작은 아랫줄 (예: "1987년 뒤로")
  text?: string;        // title/lower_third 본문
  at: number;           // 씬 내부 등장 시각(초)
  dur: number;          // 표시 길이(초)
  pos?: CardPos;
  accent?: string;      // 강조색 (기본 주황)
};

// 효과음 하나: 씬 안에서 at 초에 재생(audio_fx.py 가 모션 카드 애니메이션 시각에 맞춰 배치)
export type Sfx = {src: string; at: number; volume?: number; name?: string};

export type Scene = {
  id: number;
  start: number;        // 전체 타임라인 시작 프레임
  dur: number;          // 길이 프레임(= 그 씬 내레이션 길이)
  media: Media;
  audio?: string;       // 내레이션 wav, public 기준 경로. 예: "audio/01.wav"
  narration?: string;   // 자막 원문(= 실제 TTS 대사)
  words?: Word[];       // 카라오케 단어 타이밍(Vosk)
  cards?: Card[];
  sfx?: Sfx[];
};

export type NewsProps = {
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  title?: string;
  scenes: Scene[];
  subtitles?: boolean;  // 하단 자막 on/off (기본 on)
  theme?: string;       // "clean" = 화이트+파랑 자막(흰 알약 배경·남색 글자·파랑 강조). 없으면 기존 흰 글자+노랑 강조
  subtitleMaxChars?: number; // 자막 한 줄 최대 글자수(공백 포함, 기본 22). 항상 한 줄만 표시
  bgm?: {src: string; volume?: number}; // 배경음악(영상 전체 반복, 내레이션보다 작게)
};
