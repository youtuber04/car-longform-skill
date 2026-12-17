import React from "react";
import {AbsoluteFill, Audio, interpolate, Sequence, staticFile, useVideoConfig} from "remotion";
import {NewsProps, Scene} from "./types";
import {KenBurnsImage} from "./components/KenBurnsImage";
import {FootageClip} from "./components/FootageClip";
import {TextCard} from "./components/TextCard";
import {Subtitles} from "./components/Subtitles";

// 한 씬 = 영상/사진 + (내레이션 오디오) + 텍스트카드 + 하단 자막
const SceneView: React.FC<{scene: Scene; showSubs: boolean; maxChars?: number; theme?: string}> = ({
  scene,
  showSubs,
  maxChars,
  theme,
}) => {
  const {fps} = useVideoConfig();
  const m = scene.media;
  const isVideo = m.type === "footage" || m.type === "ai_video" || m.type === "motion";

  return (
    <AbsoluteFill style={{backgroundColor: "black"}}>
      {isVideo ? (
        <FootageClip src={m.src} motion={m.motion} startFrom={m.startFrom ?? 0} rate={m.rate ?? 1} />
      ) : (
        <KenBurnsImage src={m.src} motion={m.motion} />
      )}

      {scene.audio ? <Audio src={staticFile(scene.audio)} /> : null}

      {(scene.sfx ?? []).map((s, i) => (
        <Sequence key={"sfx" + i} from={Math.round((s.at ?? 0) * fps)} layout="none">
          <Audio src={staticFile(s.src)} volume={s.volume ?? 0.35} />
        </Sequence>
      ))}

      {(scene.cards ?? []).map((c, i) => (
        <Sequence
          key={i}
          from={Math.round((c.at ?? 0) * fps)}
          durationInFrames={Math.max(1, Math.round((c.dur ?? 3) * fps))}
        >
          <TextCard card={c} />
        </Sequence>
      ))}

      {showSubs && scene.narration ? (
        <Subtitles narration={scene.narration} words={scene.words ?? []} maxChars={maxChars} theme={theme} />
      ) : null}
    </AbsoluteFill>
  );
};

export const NewsVideo: React.FC<NewsProps> = (props) => {
  const showSubs = props.subtitles !== false;
  const {fps, durationInFrames} = useVideoConfig();
  const bgmVol = props.bgm?.volume ?? 0.1;
  return (
    <AbsoluteFill style={{backgroundColor: "black"}}>
      {props.bgm ? (
        // 배경음악: 영상 내내 반복, 처음 1초 페이드인·마지막 2초 페이드아웃
        <Audio
          src={staticFile(props.bgm.src)}
          loop
          volume={(f) =>
            bgmVol *
            interpolate(f, [0, fps, durationInFrames - 2 * fps, durationInFrames], [0, 1, 1, 0], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })
          }
        />
      ) : null}
      {props.scenes.map((s) => (
        <Sequence
          key={s.id}
          from={s.start}
          durationInFrames={Math.max(1, s.dur)}
          name={`scene-${s.id}`}
        >
          <SceneView scene={s} showSubs={showSubs} maxChars={props.subtitleMaxChars} theme={props.theme} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
