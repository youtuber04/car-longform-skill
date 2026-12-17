import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {Card, CardPos} from "../types";
import {bodyFont, headlineFont} from "../fonts";

// 레퍼런스의 녹색 라운드 카드(형제가 못 만난 시간 / 27년 / 1987년 뒤로) 스타일.
// 각 카드는 NewsVideo 에서 <Sequence from=at dur> 로 감싸므로 frame=0 이 등장 시점.
const posStyle = (pos: CardPos = "top-left"): React.CSSProperties => {
  const pad = 64;
  const base: React.CSSProperties = {position: "absolute"};
  switch (pos) {
    case "top-left":
      return {...base, top: pad, left: pad, alignItems: "flex-start"};
    case "top-right":
      return {...base, top: pad, right: pad, alignItems: "flex-end"};
    case "top-center":
      return {...base, top: pad, left: 0, right: 0, alignItems: "center"};
    case "center":
      return {...base, top: 0, bottom: 0, left: 0, right: 0, justifyContent: "center", alignItems: "center"};
    case "bottom-left":
      return {...base, bottom: 240, left: pad, alignItems: "flex-start"};
    case "bottom-right":
      return {...base, bottom: 240, right: pad, alignItems: "flex-end"};
    default:
      return {...base, top: pad, left: pad, alignItems: "flex-start"};
  }
};

export const TextCard: React.FC<{card: Card}> = ({card}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const accent = card.accent || "#ff9b2f";

  // 등장(슬라이드+페이드) / 퇴장(페이드)
  const enter = spring({frame, fps, config: {damping: 200}, durationInFrames: 12});
  const slide = interpolate(enter, [0, 1], [-50, 0]);
  const exit = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames - 1],
    [1, 0],
    {extrapolateLeft: "clamp", extrapolateRight: "clamp"}
  );
  const opacity = Math.min(enter, exit);

  const box: React.CSSProperties = {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    background: "rgba(34, 61, 45, 0.88)",
    borderRadius: 22,
    padding: "22px 34px",
    boxShadow: "0 12px 40px rgba(0,0,0,0.35)",
    transform: `translateX(${slide}px)`,
    opacity,
    maxWidth: card.type === "title" ? "82%" : "46%", // 제목은 한 줄에 들어가게 넓게
    wordBreak: "keep-all", // 한글이 '식당/을'처럼 글자 중간에서 끊기지 않게 단어 단위로 줄바꿈
  };

  const isStat = card.type === "stat";

  return (
    <AbsoluteFill style={{display: "flex", ...posStyle(card.pos)} as React.CSSProperties}>
      <div style={box}>
        {isStat ? (
          <>
            {card.label ? (
              <div style={{fontFamily: bodyFont, fontWeight: 700, fontSize: 44, color: "#eaf3ee"}}>
                {card.label}
              </div>
            ) : null}
            {card.value ? (
              <div style={{fontFamily: headlineFont, fontSize: 130, lineHeight: 1, color: accent}}>
                {card.value}
              </div>
            ) : null}
            {card.sub ? (
              <div style={{fontFamily: bodyFont, fontWeight: 700, fontSize: 44, color: "#eaf3ee"}}>
                {card.sub}
              </div>
            ) : null}
          </>
        ) : (
          <div
            style={{
              fontFamily: headlineFont,
              fontSize: card.type === "title" ? 86 : 54,
              lineHeight: 1.15,
              color: "#ffffff",
            }}
          >
            {card.text}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
