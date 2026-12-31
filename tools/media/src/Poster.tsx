import { AbsoluteFill, Img, staticFile } from "remotion";
import { color, sans, serif } from "./theme";
import type { Timeline } from "./timeline";

/** The cover of each film: a real picture of it, its name and how long it takes. */
export function Poster({ tour }: { tour: Timeline }) {
  const pt = tour.lang === "pt";
  const answers = tour.beats.find((beat) => beat.shot === "ats_answers");
  // Only the full tour has that scene; the short film shows the proofs instead.
  const shown = answers ?? tour.beats.find((beat) => beat.shot === "ats_proof");
  const picture = shown?.film?.frames.at(-1)?.[1];
  const seconds = Math.round(tour.frames / tour.fps);
  const length = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  return (
    <AbsoluteFill style={{ background: color.canvas, color: color.ink, fontFamily: sans }}>
      {picture && (
        <Img
          src={staticFile(`shots/${shown?.shot}/${picture}`)}
          style={{
            position: "absolute",
            left: 860,
            top: 130,
            width: 1460,
            borderRadius: 12,
            boxShadow: "0 0 0 1px #14213a1f, 0 24px 70px #14213a40",
          }}
        />
      )}
      <div style={{ position: "absolute", left: 110, top: 130, width: 690 }}>
        <Img src={staticFile("logo.svg")} style={{ width: 380 }} />
        <h1 style={{ font: `600 92px/1.06 ${serif}`, letterSpacing: "-.01em", margin: "84px 0 0" }}>
          {pt ? "O que o seu currículo já prova para a vaga" : "What your resume already proves for the job"}
        </h1>
        <div style={{ display: "flex", alignItems: "center", gap: 30, marginTop: 70 }}>
          <div
            style={{
              width: 124,
              height: 124,
              borderRadius: 62,
              background: color.brand,
              display: "grid",
              placeItems: "center",
            }}
          >
            <svg width="50" height="56" viewBox="0 0 50 56">
              <path d="M6 3 L46 28 L6 53 Z" fill="#fff" stroke="#fff" strokeWidth="5" strokeLinejoin="round" />
            </svg>
          </div>
          <div style={{ fontSize: 38, lineHeight: 1.3 }}>
            <b>{answers ? (pt ? "Tour em português" : "Tour in English") : pt ? "Versão curta" : "Short version"}</b>
            <br />
            <span style={{ color: color.quiet }}>
              {length} {pt ? "com voz e legendas" : "with voice and captions"}
            </span>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
}
