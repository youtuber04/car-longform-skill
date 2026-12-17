import React from "react";
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {Motion} from "../types";

// 정지 사진에 Ken Burns(서서히 확대/이동) 모션. 인트로 AI 사진 기본값.
export const KenBurnsImage: React.FC<{src: string; motion?: Motion}> = ({
  src,
  motion = "kenburns_in",
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const p = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateRight: "clamp",
  });

  let scale = 1;
  let tx = 0;
  let ty = 0;
  switch (motion) {
    case "kenburns_in":
      scale = 1 + 0.12 * p;
      tx = -2 * p;
      ty = -1 * p;
      break;
    case "kenburns_out":
      scale = 1.12 - 0.12 * p;
      break;
    case "zoom_in":
      scale = 1 + 0.08 * p;
      break;
    case "zoom_out":
      scale = 1.08 - 0.08 * p;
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
      <Img
        src={staticFile(src)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${scale}) translate(${tx}%, ${ty}%)`,
        }}
      />
    </AbsoluteFill>
  );
};
