/**
 * Puts voice, pictures and script together: node build.mjs <pt|en> <voice folder> <shots folder> <out>
 *
 * Writes what the film reads (public/), the mixed narration, and the texts that go beside the
 * video: captions (VTT and SRT), chapters and transcript.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../..");
const [lang, voice, shots, out, only] = process.argv.slice(2);
const FPS = 30;
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const script = read(path.join(here, "script/tour.json"));
const words = read(path.join(voice, "words.json"));
const seconds = read(path.join(voice, "seconds.json"));
const kept = only?.split(",");

const chapters = [];
const beats = [];
let frame = 0;
for (const chapter of script) {
  const wanted = chapter.beats.filter((beat) => !kept || kept.includes(beat.id));
  if (!wanted.length) continue;
  chapters.push({ id: chapter.ch, title: chapter[lang], start: frame });
  wanted.forEach((beat, i) => {
    const file = path.join(shots, beat.shot, "shot.json");
    const film = beat.shot.startsWith("card:") ? undefined : read(file);
    const lead = Math.round((i ? 0.3 : 0.75) * FPS);
    const said = Math.max(seconds[beat.id] + 0.45, film?.seconds ?? 0);
    const last = wanted.at(-1) === beat && chapter === script.at(-1) ? 2.5 : 0;
    const length = lead + Math.ceil((said + last) * FPS);
    beats.push({
      id: beat.id, shot: beat.shot, tag: beat.tag, chapter: chapters.length - 1,
      start: frame, length, lead, words: words[beat.id], film,
    });
    frame += length;
  });
}
const version = /version = "([^"]+)"/.exec(fs.readFileSync(path.join(root, "pyproject.toml"), "utf8"))[1];

const pub = path.join(out, "public");
fs.rmSync(pub, { recursive: true, force: true });
fs.mkdirSync(path.join(pub, "fonts"), { recursive: true });
fs.writeFileSync(
  path.join(pub, "timeline.json"),
  JSON.stringify({ lang, fps: FPS, frames: frame, version, chapters, beats }),
);
const font = (family, file) =>
  path.join(root, "apps/web/node_modules/@fontsource-variable", family, "files", file);
for (const [from, to] of [
  [font("atkinson-hyperlegible-next", "atkinson-hyperlegible-next-latin-wght-normal.woff2"), "fonts/atkinson-next.woff2"],
  [font("atkinson-hyperlegible-mono", "atkinson-hyperlegible-mono-latin-wght-normal.woff2"), "fonts/atkinson-mono.woff2"],
  [font("source-serif-4", "source-serif-4-latin-opsz-normal.woff2"), "fonts/source-serif.woff2"],
  [path.join(root, "docs/assets/logo.svg"), "logo.svg"],
])
  fs.copyFileSync(from, path.join(pub, to));
for (const beat of beats.filter((b) => b.film)) {
  const folder = path.join(pub, "shots", beat.shot);
  fs.mkdirSync(folder, { recursive: true });
  for (const [, file] of beat.film.frames) {
    const target = path.join(folder, file);
    if (!fs.existsSync(target)) fs.linkSync(path.join(shots, beat.shot, file), target);
  }
}

// The narration: every beat at its place, then brought to -16 LUFS with peaks under -1.5 dBTP.
const ffmpeg = (args) => execFileSync("ffmpeg", ["-hide_banner", "-y", ...args], { stdio: ["ignore", "pipe", "pipe"], encoding: "utf8" });
const mixed = path.join(out, "mixed.wav");
const at = (beat) => Math.round(((beat.start + beat.lead) * 1000) / FPS);
ffmpeg([
  ...beats.flatMap((beat) => ["-i", path.join(voice, `${beat.id}.wav`)]),
  "-filter_complex",
  beats.map((beat, i) => `[${i}]aresample=48000,highpass=f=70,adelay=${at(beat)}[s${i}]`).join(";") +
    `;${beats.map((_, i) => `[s${i}]`).join("")}amix=${beats.length}:normalize=0:dropout_transition=0,apad=whole_dur=${frame / FPS}[a]`,
  "-map", "[a]", "-ac", "1", mixed,
]);
const loud = "loudnorm=I=-16:TP=-1.5:LRA=11";
const report = path.join(out, "loudness.txt");
execFileSync("ffmpeg", ["-hide_banner", "-i", mixed, "-af", `${loud}:print_format=json`, "-f", "null", "-"], {
  stdio: ["ignore", "ignore", fs.openSync(report, "w")],
});
const found = JSON.parse(/\{[^{}]*input_i[^{}]*\}/.exec(fs.readFileSync(report, "utf8"))[0]);
ffmpeg([
  "-i", mixed, "-af",
  `${loud}:measured_I=${found.input_i}:measured_TP=${found.input_tp}:measured_LRA=${found.input_lra}:measured_thresh=${found.input_thresh}:offset=${found.target_offset}:linear=true`,
  "-ar", "48000", "-ac", "2", path.join(pub, "narration.wav"),
]);

// Captions: whole phrases of at most two lines, timed by the words.
const LINE = 42;
const cues = [];
const size = (part) => part.map(([w]) => w).join(" ").length;
/** A sentence that does not fit is cut near its middle, at a pause, never after a small word. */
function split(part) {
  if (size(part) <= LINE * 1.9) return [part];
  let best = [Infinity, 1];
  for (let i = 1; i < part.length; i++) {
    const pause = /[,;]$/.test(part[i - 1][0]) ? -30 : part[i - 1][0].length < 4 ? 25 : 0;
    const cost = Math.abs(size(part.slice(0, i)) - size(part.slice(i))) + pause;
    if (cost < best[0]) best = [cost, i];
  }
  return [...split(part.slice(0, best[1])), ...split(part.slice(best[1]))];
}
for (const beat of beats) {
  const offset = (beat.start + beat.lead) / FPS;
  let sentence = [];
  beat.words.forEach((word, i) => {
    sentence.push(word);
    if (!/[.?!:]$/.test(word[0]) && i + 1 < beat.words.length) return;
    for (const part of split(sentence))
      cues.push({ from: offset + part[0][1], to: offset + part.at(-1)[2], words: part.map(([w]) => w) });
    sentence = [];
  });
}
cues.forEach((cue, i) => {
  const next = cues[i + 1]?.from ?? frame / FPS;
  const reading = cue.words.join(" ").length / 17; // characters a person reads in a second
  cue.to = Math.min(next - 0.04, Math.max(cue.to + 0.25, cue.from + Math.max(1.2, reading)));
});
const lines = (list) => {
  const text = list.join(" ");
  if (text.length <= LINE) return text;
  let best = [Infinity, text];
  for (let i = 1; i < list.length; i++) {
    const [a, b] = [list.slice(0, i).join(" "), list.slice(i).join(" ")];
    const cost = Math.max(a.length, b.length) + (/[,.;:?!]$/.test(list[i - 1]) ? -8 : 0);
    if (cost < best[0]) best = [cost, `${a}\n${b}`];
  }
  return best[1];
};
const clock = (s, mark = ".") => {
  const ms = Math.round(s * 1000);
  const part = (n, size = 2) => String(n).padStart(size, "0");
  return `${part(Math.floor(ms / 3.6e6))}:${part(Math.floor(ms / 6e4) % 60)}:${part(Math.floor(ms / 1000) % 60)}${mark}${part(ms % 1000, 3)}`;
};
const code = lang === "pt" ? "pt-BR" : "en";
const save = (name, text) => fs.writeFileSync(path.join(out, name), text);
save(`captions.${code}.vtt`, `WEBVTT\n\n${cues.map((c) => `${clock(c.from)} --> ${clock(c.to)}\n${lines(c.words)}\n`).join("\n")}`);
save(`captions.${code}.srt`, cues.map((c, i) => `${i + 1}\n${clock(c.from, ",")} --> ${clock(c.to, ",")}\n${lines(c.words)}\n`).join("\n"));
const starts = chapters.map((c, i) => ({ ...c, from: c.start / FPS, to: (chapters[i + 1]?.start ?? frame) / FPS }));
save(`chapters.${code}.vtt`, `WEBVTT\n\n${starts.map((c) => `${clock(c.from)} --> ${clock(c.to)}\n${c.title}\n`).join("\n")}`);
save(
  `tour.${code}.json`,
  JSON.stringify(
    {
      lang: code, seconds: Number((frame / FPS).toFixed(2)), version,
      chapters: starts.map((c, i) => ({
        id: c.id, title: c.title, start: Number(c.from.toFixed(2)),
        text: beats.filter((b) => b.chapter === i).map((b) => script.flatMap((x) => x.beats).find((x) => x.id === b.id)[lang]),
      })),
    },
    null, 1,
  ),
);
const quick = cues.filter((c) => c.words.join(" ").length / (c.to - c.from) > 21);
console.log(`${lang}: ${clock(frame / FPS)}, ${beats.length} beats, ${cues.length} captions (${quick.length} faster than 21 characters a second), ${found.input_i} LUFS before`);
