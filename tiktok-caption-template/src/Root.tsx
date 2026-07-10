import { Composition, staticFile } from "remotion";
import { CaptionedVideo } from "./CaptionedVideo";

// Each <Composition> is an entry in the sidebar!

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CaptionedVideo"
      component={CaptionedVideo}
      width={1080}
      height={1920}
      fps={60}
      durationInFrames={2877}
      defaultProps={{
        src: staticFile("spanish_combined_lipsync_fixed.mp4"),
      }}
    />
  );
};
