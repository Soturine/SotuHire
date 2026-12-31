import { type FC, useEffect, useState } from "react";
import { Composition, continueRender, delayRender, staticFile } from "remotion";
import { loadTimeline, type Timeline } from "./timeline";
import { Film } from "./Film";
import { Poster } from "./Poster";

const FONTS = [
  ["Atkinson Hyperlegible Next", "fonts/atkinson-next.woff2", "200 800"],
  ["Atkinson Hyperlegible Mono", "fonts/atkinson-mono.woff2", "200 800"],
  ["Source Serif 4", "fonts/source-serif.woff2", "200 900"],
] as const;

type Props = { tour: Timeline | null };
const withFonts = (Picture: FC<{ tour: Timeline }>) => function WithFonts({ tour }: Props) {
  const [wait] = useState(() => delayRender("fonts"));
  useEffect(() => {
    Promise.all(
      FONTS.map(async ([family, file, weight]) => {
        const face = new FontFace(family, `url(${staticFile(file)})`, { weight });
        document.fonts.add(await face.load());
      }),
    ).then(() => continueRender(wait));
  }, [wait]);
  return tour && <Picture tour={tour} />;
};
const TourFilm = withFonts(Film);
const TourPoster = withFonts(Poster);

const metadata = async () => {
  const tour = await loadTimeline();
  return { props: { tour }, durationInFrames: tour.frames, fps: tour.fps };
};
const size = { width: 1920, height: 1080, fps: 30, durationInFrames: 1 };
const defaultProps: Props = { tour: null };

export function Root() {
  return (
    <>
      <Composition id="tour" component={TourFilm} {...size} defaultProps={defaultProps} calculateMetadata={metadata} />
      <Composition id="poster" component={TourPoster} {...size} defaultProps={defaultProps} calculateMetadata={metadata} />
    </>
  );
}
