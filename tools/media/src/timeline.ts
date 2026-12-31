import { createContext, useContext } from "react";
import { staticFile } from "remotion";

export type Lang = "pt" | "en";
export type Word = [text: string, start: number, end: number];
/** What `capture/recorder.mjs` wrote. Times are milliseconds after the voice starts. */
export type Shot = {
  frames: [at: number, file: string, phone?: 1][];
  pointer: [from: number, to: number, x: number, y: number][];
  clicks: number[];
  zoom: [at: number, x: number, y: number, scale: number][];
  marks?: [from: number, to: number, x: number, y: number, w: number, h: number][];
};
export type Beat = {
  id: string;
  shot: string;
  tag?: string;
  chapter: number;
  /** In frames of the film; `lead` is the silence before the voice. */
  start: number;
  length: number;
  lead: number;
  words: Word[];
  film?: Shot;
};
export type Timeline = {
  lang: Lang;
  fps: number;
  frames: number;
  version: string;
  chapters: { title: string; start: number }[];
  beats: Beat[];
};

export const loadTimeline = async (): Promise<Timeline> =>
  (await fetch(staticFile("timeline.json"))).json();

export const Tour = createContext<Timeline | null>(null);
export function useTour(): Timeline {
  const tour = useContext(Tour);
  if (!tour) throw new Error("outside the tour");
  return tour;
}

const bare = (text: string) =>
  text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

/** The frame, within the beat, in which the voice reaches a word. */
export function said(beat: Beat, fps: number, word: string): number {
  const wanted = word.split(" ").map(bare);
  const spoken = beat.words.map(([text]) => bare(text));
  const i = spoken.findIndex((_, k) => wanted.every((w, j) => (spoken[k + j] ?? "").startsWith(w)));
  const at = beat.words[i];
  if (!at) throw new Error(`"${word}" is not said in ${beat.id}`);
  return beat.lead + Math.round(at[1] * fps);
}
