import { AbsoluteFill, Html5Audio, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { cards } from "./cards";
import { Screen } from "./Screen";
import { color, sans, stage } from "./theme";
import { type Beat, Tour, type Timeline } from "./timeline";

const FADE = 8;
const TAGS: Record<string, Record<string, string>> = {
  sample: { pt: "Dados de exemplo", en: "Sample data" },
  diagram: { pt: "Diagrama", en: "Diagram" },
  localai: { pt: "IA de verdade, neste computador", en: "Real AI, on this computer" },
};
const FICTION = { pt: "Pessoas e vagas fictícias", en: "Fictional people and jobs" };

export function Film({ tour }: { tour: Timeline }) {
  return (
    <Tour.Provider value={tour}>
      <AbsoluteFill style={{ background: color.canvas, color: color.ink, fontFamily: sans }}>
        {tour.beats.map((beat, i) => (
          <Sequence
            key={beat.id}
            name={`${beat.id} ${beat.shot}`}
            from={beat.start}
            durationInFrames={beat.length + (i + 1 < tour.beats.length ? FADE : 0)}
          >
            <Scene beat={beat} first={i === 0} />
          </Sequence>
        ))}
        <Strip tour={tour} />
        <Html5Audio src={staticFile("narration.wav")} />
      </AbsoluteFill>
    </Tour.Provider>
  );
}

function Scene({ beat, first }: { beat: Beat; first: boolean }) {
  const opacity = interpolate(useCurrentFrame(), [0, FADE], [first ? 1 : 0, 1], {
    extrapolateRight: "clamp",
  });
  const Card = cards[beat.shot];
  return (
    <AbsoluteFill style={{ opacity, background: color.canvas }}>
      {beat.film ? <Screen beat={beat} film={beat.film} /> : Card && <Card beat={beat} />}
    </AbsoluteFill>
  );
}

/** Above everything: which part of the tour this is, how far along, and what kind of picture. */
function Strip({ tour }: { tour: Timeline }) {
  const frame = useCurrentFrame();
  const beat = tour.beats.findLast((b) => frame >= b.start) ?? tour.beats[0];
  if (!beat) return null;
  const tag = beat.tag && TAGS[beat.tag]?.[tour.lang];
  const begins = tour.chapters[beat.chapter]?.start ?? 0;
  return (
    <div
      style={{
        position: "absolute",
        left: stage.x,
        width: stage.width,
        top: 0,
        height: stage.y,
        display: "flex",
        alignItems: "center",
        gap: 28,
        fontSize: 27,
      }}
    >
      <div style={{ display: "flex", gap: 6 }}>
        {tour.chapters.map((c, i) => (
          <i
            key={c.title}
            style={{
              width: i === beat.chapter ? 34 : 12,
              height: 8,
              borderRadius: 4,
              background: i <= beat.chapter ? color.brand : color.line,
            }}
          />
        ))}
      </div>
      <strong
        style={{
          fontWeight: 650,
          opacity: interpolate(frame - begins, [0, 12], [0, 1], { extrapolateRight: "clamp" }),
        }}
      >
        {tour.chapters[beat.chapter]?.title}
      </strong>
      <span style={{ flex: 1 }} />
      {tag && (
        <span style={{ background: color.amber, borderRadius: 6, padding: "3px 14px", fontWeight: 600 }}>
          {tag}
        </span>
      )}
      {beat.film && <span style={{ color: color.quiet }}>{FICTION[tour.lang]}</span>}
    </div>
  );
}
