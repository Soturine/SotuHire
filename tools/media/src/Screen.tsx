import type { ReactNode } from "react";
import { Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { color, stage } from "./theme";
import type { Beat, Shot } from "./timeline";

const PAGE = { width: 1280, height: 720 };
const FIT = stage.width / PAGE.width;
const smooth = Easing.inOut(Easing.cubic);
const between = (now: number, from: number, to: number, a: number, b: number) =>
  interpolate(now, [from, Math.max(to, from + 1)], [a, b], {
    easing: smooth,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

/** Pictures of the running app, with the pointer, the clicks and the camera the recorder wrote. */
export function Screen({ beat, film }: { beat: Beat; film: Shot }) {
  const { fps } = useVideoConfig();
  const now = ((useCurrentFrame() - beat.lead) * 1000) / fps;
  const shown = film.frames.findLast(([at]) => at <= now + 1) ?? film.frames[0];
  if (!shown) return null;
  const src = staticFile(`shots/${beat.shot}/${shown[1]}`);
  if (shown[2]) return <Phone src={src} />;
  const [x, y, scale] = camera(film, now);
  return (
    <Window>
      <div
        style={{
          width: PAGE.width,
          height: PAGE.height,
          transformOrigin: "0 0",
          transform: `scale(${FIT * scale}) translate(${PAGE.width / scale / 2 - x}px, ${PAGE.height / scale / 2 - y}px)`,
        }}
      >
        <Img src={src} style={{ width: "100%", height: "100%", display: "block" }} />
        {film.marks?.map(([from, to, left, top, width, height]) => (
          <div
            key={from}
            style={{
              position: "absolute",
              left: left - 7,
              top: top - 7,
              width: width + 14,
              height: height + 14,
              borderRadius: 10,
              border: `3px solid ${color.amber}`,
              boxShadow: "0 0 0 1px #14213a66",
              opacity: Math.min(between(now, from, from + 180, 0, 1), between(now, to, to + 200, 1, 0)),
            }}
          />
        ))}
        <Pointer film={film} now={now} />
      </div>
    </Window>
  );
}

export function Window({ children }: { children: ReactNode }) {
  return (
    <div
      style={{
        position: "absolute",
        left: stage.x,
        top: stage.y,
        width: stage.width,
        height: stage.height,
        overflow: "hidden",
        borderRadius: 14,
        background: color.paper,
        boxShadow: "0 0 0 1px #14213a26, 0 14px 40px #14213a29",
      }}
    >
      {children}
    </div>
  );
}

function Phone({ src }: { src: string }) {
  const height = stage.height - 4;
  return (
    <div
      style={{
        position: "absolute",
        left: 960 - (height * 390) / 844 / 2,
        top: stage.y,
        height,
        border: `10px solid ${color.ink}`,
        borderRadius: 44,
        overflow: "hidden",
        boxSizing: "border-box",
      }}
    >
      <Img src={src} style={{ height: "100%", display: "block" }} />
    </div>
  );
}

/** Center and scale at a moment. A new move starts from wherever the last one had got to. */
function camera(film: Shot, now: number): [number, number, number] {
  let state: [number, number, number] = [PAGE.width / 2, PAGE.height / 2, 1];
  film.zoom.forEach(([at, x, y, scale], i) => {
    if (now < at) return;
    const until = Math.min(now, film.zoom[i + 1]?.[0] ?? Infinity);
    const part = between(until, at, at + 700, 0, 1);
    const to = [x, y, scale] as const;
    state = state.map((from, k) => from + (to[k]! - from) * part) as typeof state;
  });
  return state;
}

function Pointer({ film, now }: { film: Shot; now: number }) {
  const first = film.pointer[0];
  if (!first || now < first[0] - 250) return null;
  let [x, y] = [Math.min(first[2] + 150, PAGE.width - 30), Math.min(first[3] + 110, PAGE.height - 30)];
  for (const [from, to, toX, toY] of film.pointer) {
    if (now < from) break;
    [x, y] = [between(now, from, to, x, toX), between(now, from, to, y, toY)];
  }
  const click = film.clicks.findLast((at) => at <= now && now < at + 420);
  return (
    <div style={{ position: "absolute", left: x, top: y, opacity: between(now, first[0] - 250, first[0], 0, 1) }}>
      {click !== undefined && (
        <i
          style={{
            position: "absolute",
            left: -26,
            top: -26,
            width: 52,
            height: 52,
            borderRadius: 26,
            border: `4px solid ${color.amber}`,
            transform: `scale(${between(now, click, click + 420, 0.25, 1)})`,
            opacity: between(now, click + 120, click + 420, 1, 0),
          }}
        />
      )}
      <svg width="24" height="30" viewBox="0 0 24 30" style={{ position: "absolute", left: -3, top: -2 }}>
        <path
          d="M3 2v22l5.6-5.2 3.7 8.6 4.2-1.8-3.7-8.4h7.7z"
          fill={color.ink}
          stroke="#fff"
          strokeWidth="2"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}
