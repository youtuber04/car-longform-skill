import React from "react";
import {Composition} from "remotion";
import {NewsVideo} from "./NewsVideo";
import {NewsProps} from "./types";
import propsData from "./props.json";

// build_props.py 가 덮어쓰는 props.json 이 영상의 전부를 결정한다.
// 길이/해상도/씬 구성 모두 여기서 읽어온다.
const props = propsData as unknown as NewsProps;

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="NewsVideo"
      component={NewsVideo as React.FC<Record<string, unknown>>}
      durationInFrames={Math.max(1, props.durationInFrames)}
      fps={props.fps}
      width={props.width}
      height={props.height}
      defaultProps={props as unknown as Record<string, unknown>}
    />
  );
};
