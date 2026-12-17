import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Word} from "../types";
import {fitText} from "@remotion/layout-utils";
import {bodyFont} from "../fonts";

// 하단 중앙 자막 — 문장 단위로 '한 줄'만 보인다(사용자 지시 2026-10-23: 문장 단위 한 줄씩).
// 내레이션을 문장(. ? ! 로 끝나는 단어까지)으로 나누고, 지금 말하는 문장만 한 줄로 보여준다.
// 긴 문장도 두 줄로 넘기지 않고 글자 크기를 줄여 한 줄에 맞춘다.
// words(Vosk 타이밍)가 있으면 말하는 단어를 노란색으로 강조(카라오케). 자막 텍스트 = 실제 내레이션(축약 X).

type Tok = {text: string; start: number; end: number};

const SENT_END = /[.?!。…][\"'”’)\]]*$/;

// 단어들을 문장 단위로 묶는다.
const sentences = (toks: Tok[]): Tok[][] => {
  const out: Tok[][] = [];
  let cur: Tok[] = [];
  for (const t of toks) {
    cur.push(t);
    if (SENT_END.test(t.text)) {
      out.push(cur);
      cur = [];
    }
  }
  if (cur.length) out.push(cur);
  return out;
};

// 한 줄(1920px, 좌우 여백 각 80px)에 들어가는 글자 크기 — 실제 폰트로 폭을 재서 맞춘다(@remotion/layout-utils fitText).
// 단어마다 좌우 margin 8px(=단어당 16px)이 붙으므로 그만큼 뺀 폭에 맞춘다. 강조 단어 scale(1.06)·외곽선 여유로 0.95배.
// (예전엔 글자 수로 어림하고 최소 34px 로 막아서, 68자 긴 문장이 화면 밖으로 넘쳤다 — 2026-10-23)
const fitSize = (line: Tok[], base: number): number => {
  const text = line.map((t) => t.text).join(" ");
  const within = 1760 - 16 * line.length;
  try {
    const {fontSize} = fitText({text, withinWidth: within, fontFamily: bodyFont, fontWeight: "900"});
    return Math.max(18, Math.min(base, Math.floor(fontSize * 0.95)));
  } catch {
    const chars = line.reduce((a, t) => a + [...t.text].length, 0);
    return Math.max(18, Math.min(base, Math.floor(within / Math.max(1, chars * 1.05))));
  }
};

export const Subtitles: React.FC<{
  narration: string;
  words: Word[];
  maxChars?: number;
  theme?: string;
}> = ({narration, words, theme}) => {
  const clean = theme === "clean";
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = frame / fps;
  const total = durationInFrames / fps;

  // 타이밍이 없으면 글자수 비례로 씬 길이에 고르게 배분
  let toks: Tok[];
  if (words && words.length > 0) {
    toks = words.map((w) => ({text: w.text, start: w.start, end: w.end}));
  } else {
    const parts = narration.split(/\s+/).filter(Boolean);
    const sum = parts.reduce((a, p) => a + p.length, 0) || 1;
    let acc = 0;
    toks = parts.map((p) => {
      const s = (acc / sum) * total;
      acc += p.length;
      return {text: p, start: s, end: (acc / sum) * total};
    });
  }
  if (toks.length === 0) return null;

  const lines = sentences(toks);

  // 현재 줄: 이미 시작한 마지막 단어가 속한 줄(단어 사이 쉼에도 자막 유지)
  let lineIdx = 0;
  lines.forEach((ln, i) => {
    if (ln[0].start <= t) lineIdx = i;
  });
  const line = lines[lineIdx];
  const activeInLine = line.findIndex((w) => t >= w.start && t < w.end);
  const karaoke = words && words.length > 0;

  const style: React.CSSProperties = clean
    ? {
        // theme "clean"(2026-10-23): 흰 알약 배경 + 남색 글자 + 파랑 강조 — 흰 화면·실사 어디서나 읽힌다
        whiteSpace: "nowrap",
        textAlign: "center",
        fontFamily: bodyFont,
        fontWeight: 900,
        fontSize: Math.min(54, fitSize(line, 60) - 2),
        lineHeight: 1.3,
        color: "#0A2A6B",
        background: "rgba(255,255,255,0.94)",
        padding: "12px 34px 14px",
        borderRadius: 999,
        border: "1.5px solid rgba(31,107,255,0.18)",
        boxShadow: "0 14px 40px rgba(10,42,107,0.28)",
      }
    : {
        whiteSpace: "nowrap", // 절대 두 줄로 넘어가지 않게
        textAlign: "center",
        fontFamily: bodyFont,
        fontWeight: 900,
        fontSize: fitSize(line, 60),
        lineHeight: 1.3,
        color: "#ffffff",
        WebkitTextStroke: "3px rgba(0,0,0,0.92)",
        textShadow: "0 4px 16px rgba(0,0,0,0.85)",
        paintOrder: "stroke fill",
      };
  const hot = clean ? "#1F6BFF" : "#ffe24a";
  const base = clean ? "#0A2A6B" : "#ffffff";

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: "7%",
      }}
    >
      <div style={style}>
        {line.map((tok, i) => {
          const active = karaoke && i === activeInLine;
          return (
            <span
              key={i}
              style={{
                display: "inline-block",
                margin: "0 8px",
                color: active ? hot : base,
                transform: active ? "scale(1.06)" : "none",
              }}
            >
              {tok.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
