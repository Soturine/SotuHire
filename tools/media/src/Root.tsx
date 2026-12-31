import { useEffect, useState } from "react";
import { Composition, continueRender, delayRender, staticFile } from "remotion";
import { loadTimeline, type Timeline } from "./timeline";
import { Film } from "./Film";

const FONTS = [
  ["Atkinson Hyperlegible Next", "fonts/atkinson-next.woff2", "200 800"],
  ["Atkinson Hyperlegible Mono", "fonts/atkinson-mono.woff2", "200 800"],
  ["Source Serif 4", "fonts/source-serif.woff2", "200 900"],
] as const;

function WithFonts({ tour }: { tour: Timeline | null }) {
  const [wait] = useState(() => delayRender("fonts"));
  useEffect(() => {
    Promise.all(
      FONTS.map(async ([family, file, weight]) => {
        const face = new FontFace(family, `url(${staticFile(file)})`, { weight });
        document.fonts.add(await face.load());
      }),
    ).then(() => continueRender(wait));
  }, [wait]);
  return tour && <Film tour={tour} />;
}

export function Root() {
  return (
    <Composition
      id="tour"
      component={WithFonts}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={1}
      defaultProps={{ tour: null as Timeline | null }}
      calculateMetadata={async () => {
        const tour = await loadTimeline();
        return { props: { tour }, durationInFrames: tour.frames, fps: tour.fps };
      }}
    />
  );
}
