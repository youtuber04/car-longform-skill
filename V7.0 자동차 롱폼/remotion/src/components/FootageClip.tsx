import React from "react";
import {AbsoluteFill, interpolate, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {Motion} from "../types";

// 푸티지(실사 영상) 클립. 원본 소리는 끄고(muted) 내레이션만 들리게 한다.
// startFrom: 클립의 몇 프레임부터 쓸지(원하는 구간 선택).
// rate: 재생 배율. 편집본 소스는 컷이 짧아 씬보다 짧을 때가 있다 → 느리게 재생해 끝까지 채운다.
export const FootageClip: React.FC<{
  src: string;
  motion?: Motion;
  startFrom?: number;
  rate?: number;
}> = ({src, motion = "none", startFrom = 0, rate = 1}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const p = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateRight: "clamp",
  });

  let scale = 1;
  let tx = 0;
  switch (motion) {
    case "zoom_in":
      scale = 1 + 0.08 * p;
      break;
    case "zoom_out":
      scale = 1.08 - 0.08 * p;
      break;
    case "kenburns_in":
      scale = 1 + 0.1 * p;
      break;
    case "pan_left":
      scale = 1.1;
      tx = 4 - 8 * p;
      break;
    case "pan_right":
      scale = 1.1;
      tx = -4 + 8 * p;
      break;
    default:
      scale = 1;
  }

  return (
    <AbsoluteFill style={{overflow: "hidden", backgroundColor: "black"}}>
      <OffthreadVideo
        src={staticFile(src)}
        startFrom={startFrom}
        playbackRate={rate}
        muted
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${scale}) translateX(${tx}%)`,
        }}
      />
    </AbsoluteFill>
  );
};
