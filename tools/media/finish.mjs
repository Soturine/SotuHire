/**
 * From the pictures and voices to the finished files, for both languages and both lengths:
 *
 *   node finish.mjs <voice folder> <shots folder> <work folder> <commit filmed> [chromium]
 *
 * The videos stay in the work folder, to be attached to a GitHub release. Covers, captions,
 * chapters, transcripts and the manifest go to docs/assets/tour, and are part of the site.
 */
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../..");
const docs = path.join(root, "docs/assets/tour");
const [voice, shots, work, commit, chromium] = process.argv.slice(2);
const RELEASE = "tour-v1";
const DOWNLOAD = `https://github.com/Soturine/SotuHire/releases/download/${RELEASE}/`;
// The short film keeps what a person who evaluates the project looks for first.
const KINDS = { tour: undefined, short: "a2,g3,g4,g5,k2,m1,m2,m3,m4,n2" };
const LANGS = { pt: ["pt-BR", "por", "Tour do SotuHire"], en: ["en", "eng", "SotuHire tour"] };

const run = (command, args) => execFileSync(command, args, { cwd: here, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
const remotion = (...args) =>
  run(process.execPath, [
    path.join(here, "node_modules/@remotion/cli/remotion-cli.js"), ...args, "--log=error",
    ...(chromium ? [`--browser-executable=${chromium}`] : []),
  ]);
/** Loudness and black frames of the finished file, as ffmpeg measures them. */
const measure = (file) => {
  const { stderr } = spawnSync(
    "ffmpeg",
    ["-hide_banner", "-i", file, "-vf", "blackdetect=d=0.1:pix_th=0.08", "-af", "ebur128=peak=true", "-f", "null", "-"],
    { encoding: "utf8", maxBuffer: 1 << 28 },
  );
  const summary = stderr.slice(stderr.lastIndexOf("Summary:"));
  return {
    lufs: Number(/I:\s+(-?[\d.]+) LUFS/.exec(summary)[1]),
    true_peak_dbtp: Number(/Peak:\s+(-?[\d.]+) dBFS/.exec(summary)[1]),
    black_frames: (stderr.match(/black_start/g) ?? []).length,
  };
};

fs.mkdirSync(docs, { recursive: true });
const videos = [];
for (const [kind, beats] of Object.entries(KINDS))
  for (const [lang, [code, iso, title]] of Object.entries(LANGS)) {
    const out = path.join(work, `${kind}-${lang}`);
    fs.mkdirSync(out, { recursive: true });
    console.log(run(process.execPath, ["build.mjs", lang, path.join(voice, lang), path.join(shots, lang), out, ...(beats ? [beats] : [])]).trim());
    const pub = path.join(out, "public");
    const picture = path.join(out, "picture.mp4");
    remotion("render", "src/index.ts", "tour", picture, `--public-dir=${pub}`, "--codec=h264", "--crf=18", "--color-space=bt709", "--muted", "--concurrency=8");
    const name = `sotuhire-${kind}-${code}.mp4`;
    const file = path.join(work, name);
    run("ffmpeg", [
      "-loglevel", "error", "-y", "-i", picture, "-i", path.join(pub, "narration.wav"),
      "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
      "-metadata", `title=${title}`, "-metadata:s:a:0", `language=${iso}`, "-movflags", "+faststart", file,
    ]);
    const cover = path.join(out, "poster.png");
    remotion("still", "src/index.ts", "poster", cover, `--public-dir=${pub}`);
    run("ffmpeg", ["-loglevel", "error", "-y", "-i", cover, "-vf", "scale=1280:-2:flags=lanczos", "-q:v", "3", path.join(docs, `${kind}.${code}.jpg`)]);
    for (const [from, to] of [
      [`captions.${code}.vtt`, `${kind}.${code}.vtt`],
      [`captions.${code}.srt`, `${kind}.${code}.srt`],
      [`chapters.${code}.vtt`, `${kind}.${code}.chapters.vtt`],
      [`tour.${code}.json`, `${kind}.${code}.json`],
    ])
      fs.copyFileSync(path.join(out, from), path.join(docs, to));
    const probe = JSON.parse(run("ffprobe", ["-v", "error", "-show_streams", "-show_format", "-of", "json", file]));
    const [image, sound] = ["video", "audio"].map((type) => probe.streams.find((s) => s.codec_type === type));
    videos.push({
      kind, lang: code, name, url: DOWNLOAD + name,
      bytes: Number(probe.format.size),
      sha256: createHash("sha256").update(fs.readFileSync(file)).digest("hex"),
      seconds: Number(Number(probe.format.duration).toFixed(2)),
      width: image.width, height: image.height, fps: image.r_frame_rate,
      video: `${image.codec_name} ${image.profile} ${image.pix_fmt}`,
      audio: `${sound.codec_name} ${sound.sample_rate} Hz ${sound.channels} ch`,
      ...measure(file),
    });
    console.log(videos.at(-1));
  }
const version = /version = "([^"]+)"/.exec(fs.readFileSync(path.join(root, "pyproject.toml"), "utf8"))[1];
fs.writeFileSync(path.join(docs, "manifest.json"), `${JSON.stringify({ release: RELEASE, app: { version, commit }, videos }, null, 2)}\n`);
