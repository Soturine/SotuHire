---
title: SotuHire
tagline: see what you can already prove for every job
other: .
description: Compare every job with what you can already prove. It is free, runs on your computer and changes nothing without your approval.
lang: en
hide: [navigation, toc, path]
template: home.html
sections_label: On this page
sections:
  - [how-it-works, How it works]
  - [screens, Screens]
  - [privacy, Privacy]
  - [recruiters, For recruiters]
  - [install, Install]
documentation: [en/getting-started/, Guide]
---

<div class="sotu-band sotu-band--petrol sotu-hero" markdown>
<div class="sotu-hero__words" markdown>

# See what you can already prove for every job

SotuHire compares the job with your experience and sorts it into three: what you can prove, what is
left to confirm and what you do not have yet. It is free, runs on your computer and needs no account.

[Try it now](https://soturine.github.io/SotuHire/demo/dashboard/){ .sotu-button .sotu-button--main }
[Install](#install){ .sotu-button }
{ .sotu-actions }

The demonstration opens in the browser, with fictional people. There is nothing to install.
{ .sotu-aside }

</div>

<section class="sotu-sheet" data-sotu-proof aria-labelledby="example">
<p class="sotu-sheet__note">An example with a fictional job. Confirm a fact and watch the proof change.</p>
<h2 id="example">Logistics Analyst</h2>
<div class="sotu-strip" aria-hidden="true"><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="pending"></i><i data-kind="pending"></i><i data-kind="missing"></i></div>
<p class="sotu-count" role="status" data-one="{n} requirement proven" data-many="{n} requirements proven" data-of="out of {n}" data-undo="Undo">3 requirements proven, out of 6</p>
<ul class="sotu-facts">
<li data-kind="proven"><b>Advanced Excel</b><span>Route spreadsheet used by four branches</span></li>
<li data-kind="proven"><b>Route planning</b><span>Two years in the same role</span></li>
<li data-kind="proven"><b>Delivery metrics</b><span>Monthly report you attached</span></li>
<li data-kind="pending"><b>SAP</b><span data-after="Confirmed by you just now">Found in an old resume. Still true?</span><button type="button" hidden>Confirm</button></li>
<li data-kind="pending"><b>Intermediate English</b><span data-after="Confirmed by you just now">Read from your certificate. Is it right?</span><button type="button" hidden>Confirm</button></li>
<li data-kind="missing"><b>Driving licence</b><span>Nothing in your Profile. SotuHire does not make it up.</span></li>
</ul>
</section>
</div>

<section class="sotu-band sotu-band--sheet" id="how-it-works" markdown>

## From a sentence in the resume to an answer for the job

<div class="sotu-story" data-sotu-story data-step="4" markdown>
<div class="sotu-story__scene">
<div class="sotu-sheet" role="img" aria-label="A fictional example: of four requirements of a nursing job, two are proven and go into the resume; one is left to confirm and one has no proof, and they stay out.">
<p class="sotu-story__title"><b data-1="Sentences of your resume" data-2="Sentences of your resume" data-3="Emergency room nursing" data-4="Emergency room nursing">Emergency room nursing</b><span data-1="Fictional example" data-2="Fictional example" data-3="Fictional job" data-4="Fictional job">Fictional job</span></p>
<ul class="sotu-story__rows">
<li data-kind="proven"><span class="sotu-story__ask">Emergency room</span><span class="sotu-story__fact">Triage of 60 patients per shift</span><em data-1="Suggestion" data-2="Confirmed by you" data-3="Proves the requirement" data-4="Goes into the resume">Goes into the resume</em></li>
<li data-kind="proven"><span class="sotu-story__ask">Patient safety</span><span class="sotu-story__fact">Safety protocols of the ward</span><em data-1="Suggestion" data-2="Confirmed by you" data-3="Proves the requirement" data-4="Goes into the resume">Goes into the resume</em></li>
<li data-kind="pending"><span class="sotu-story__ask">Neonatal ICU</span><span class="sotu-story__fact">Neonatal ICU course, in progress</span><em data-1="Suggestion" data-2="Left to confirm" data-3="Left to confirm" data-4="Stays out">Stays out</em></li>
<li data-kind="missing"><span class="sotu-story__ask">Technical German</span><span class="sotu-story__fact">Nothing in your Profile</span><em data-3="No proof" data-4="Stays out">Stays out</em></li>
</ul>
</div>
</div>
<ol class="sotu-story__steps">
<li><h3>Bring what you already have</h3><p>Resume, academic CV, projects or pasted text. Each sentence comes in as a suggestion, with its source written down.</p></li>
<li><h3>Confirm what is true</h3><p>Only what you confirm counts. What no longer holds, you refuse.</p></li>
<li><h3>Paste the job</h3><p>SotuHire lists what it asks for and shows, beside each item, the sentence that proves it. What is missing stays in sight.</p></li>
<li><h3>Prepare and follow it</h3><p>Accept or refuse each resume change, download it as PDF or Word and note the replies. You are the one who sends it.</p></li>
</ol>
</div>

It works for any field: health, law, education, industry, services, technology, a first job or a change
of career.
{ .sotu-aside }

</section>

<section class="sotu-band" id="screens" markdown>

## Go in and try anything

The demonstration uses the screens of the app, with fictional people and jobs. Nothing leaves your browser.

<div class="sotu-screens" data-sotu-screens markdown>
<ul class="sotu-screens__track" tabindex="0" aria-label="Screens of the app">
<li id="screen-today" data-name="Today"><a href="../demo/dashboard/"><picture><source media="(max-width: 44em)" srcset="../assets/screens/cockpit-en-phone.webp" width="780" height="1200"><img src="../assets/screens/cockpit-en.webp" width="1800" height="1125" loading="lazy" alt="Career cockpit: nine proven facts, three to confirm and the next steps"></picture><b>What to do today</b><span>What is already proven, what waits for you and the next interview.</span></a></li>
<li id="screen-prepare" data-name="Prepare"><a href="../demo/application-lab/"><picture><source media="(max-width: 44em)" srcset="../assets/screens/prepare-en-phone.webp" width="780" height="1200"><img src="../assets/screens/prepare-en.webp" width="1800" height="1125" loading="lazy" alt="Prepare an application: a change with proof can be accepted and another, without proof, is blocked"></picture><b>Prepare the application</b><span>Each change shows its proof. Without proof, it cannot be accepted.</span></a></li>
<li id="screen-resume" data-name="Resume"><a href="../demo/resume-studio/"><picture><source media="(max-width: 44em)" srcset="../assets/screens/resume-en-phone.webp" width="780" height="1200"><img src="../assets/screens/resume-en.webp" width="1800" height="1125" loading="lazy" alt="Resume Studio, with buttons to download as PDF, DOCX and JSON Resume"></picture><b>Write the resume</b><span>Write on one side and see the page on the other, same as the file.</span></a></li>
<li id="screen-applications" data-name="Applications"><a href="../demo/tracker/"><picture><source media="(max-width: 44em)" srcset="../assets/screens/tracker-en-phone.webp" width="780" height="1200"><img src="../assets/screens/tracker-en.webp" width="1800" height="1125" loading="lazy" alt="Board of applications by stage, each one with its count of requirements met"></picture><b>Follow it to the answer</b><span>From first contact to the offer, with the count of requirements on each job.</span></a></li>
</ul>
</div>

<div class="sotu-watch" markdown>
<div markdown>

### Would you rather watch?

Marina, a fictional person who works in logistics, goes from a loose resume to an application she can
follow. Recorded in the real app, with a computer-generated voice.

[2-minute version](tour.md#short){ .sotu-button }
[Chapters and transcript](tour.md){ .sotu-button }
{ .sotu-actions }

</div>
<video class="sotu-film sotu-film--tour" controls playsinline preload="none" poster="../assets/tour/tour.en.jpg" aria-label="Tour of SotuHire in English, with narration and captions">
<source src="../assets/tour/sotuhire-tour-en.mp4" type="video/mp4">
<track kind="captions" src="../assets/tour/tour.en.vtt" srclang="en" label="English" default>
<track kind="chapters" src="../assets/tour/tour.en.chapters.vtt" srclang="en" label="Chapters">
</video>
</div>

</section>

<section class="sotu-band sotu-band--sheet" id="privacy" markdown>

## What leaves your computer?

Almost nothing, and you decide. Choose how to use AI and see the difference.

<div class="sotu-border">
<fieldset>
<legend>AI help</legend>
<label><input type="radio" name="ia" value="off" checked> Off</label>
<label><input type="radio" name="ia" value="local"> On my computer</label>
<label><input type="radio" name="ia" value="cloud"> From a provider</label>
</fieldset>
<div class="sotu-border__map">
<div class="sotu-border__home"><h3>On your computer</h3><ul><li>Profile and facts</li><li>Resumes</li><li>Applications</li><li>Comparison with the job</li><li data-for="local">AI model</li></ul></div>
<div class="sotu-border__way" aria-hidden="true"><i></i></div>
<div class="sotu-border__out"><h3>Outside it</h3><ul><li>Job sources you turn on: only the query</li><li data-for="cloud">AI provider: only the excerpt needed</li></ul></div>
</div>
<div class="sotu-border__answer" aria-live="polite">
<p data-for="off"><b>No text goes to an AI.</b> This is how it comes: the comparison uses rules that run on your computer.</p>
<p data-for="local"><b>The text stays on your computer.</b> It works with a model you installed, in Ollama or LM Studio.</p>
<p data-for="cloud"><b>Only the excerpt needed goes out.</b> Before sending, the screen shows what it is for and how many items go.</p>
</div>
</div>

No cloud and no telemetry. The backup is a file of yours.
[How the context sent to the AI is limited](../04-ai/copilot-context-and-privacy.md) (in Portuguese)
{ .sotu-aside }

</section>

<section class="sotu-band" markdown>
<div class="sotu-split" markdown>
<div markdown>

## Save jobs from the browser

The extension reads the open job when you click and shows where each field came from. If SotuHire is
closed, the job waits in the browser. On public GitHub repositories, it points out what could go in
your resume.

It works in Chromium and Edge, and is not in the Chrome Web Store yet.

[Install the extension](extension.md){ .sotu-button }

</div>

![The extension in its dark theme with a job read from the page](../assets/screenshots/extension/popup-dark-english.png){ .sotu-popup loading=lazy }

</div>

<div class="sotu-limits" markdown>

## What it does not do

- **It does not apply for you.** It does not log in or send messages either.
- **It does not promise a job.** Nor an ATS approval: the count only shows what the ad asks for and you prove.
- **It does not make things up.** An AI suggestion you did not confirm stays out of the resume.
- **It is not infallible.** The comparison can be wrong, so the sentence stays beside each answer.

</div>
</section>

<section class="sotu-band sotu-band--navy" id="recruiters" markdown>

## Hiring? See how it was made

A whole product, from the problem to the published version: web app, API, browser extension, tests and
documentation in two languages.

[Watch in 2 minutes](tour.md#short){ .sotu-button .sotu-button--main }
[Code on GitHub](https://github.com/Soturine/SotuHire){ .sotu-button }
{ .sotu-actions }

<figure class="sotu-measure" markdown>
<svg viewBox="0 0 320 80" role="img" aria-label="144 squares, six of them marked as errors"><defs><pattern id="caso" width="13.333" height="13.333" patternUnits="userSpaceOnUse"><rect x="1.5" y="1.5" width="10.3" height="10.3" rx="1.5"/></pattern></defs><rect class="sotu-measure__all" width="320" height="80" fill="url(#caso)"/><g class="sotu-measure__wrong"><rect x="1.5" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="14.83" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="28.17" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="41.5" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="54.83" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="68.17" y="1.5" width="10.3" height="10.3" rx="1.5"/></g></svg>
<figcaption markdown="span">**6 errors in 144, and the target was 5.** Each square is a requirement the person did not meet, in cases written by someone who had not seen the code. In the six marked ones, the rules said "met". The number was published all the same: [how it was measured](../00-audit/2026-12-v2.4.0-ledger.md) (in Portuguese).</figcaption>
</figure>

<div class="sotu-ledger" markdown>
<div markdown>

### What was checked in 2.4.1

- **2,584 Python tests**, on every change, on Windows and Linux
- **277 browser runs**: Chromium, Firefox and WebKit
- **14 journeys** with the real API and database
- **69 checks** of the packaged extension
- Gemini, OpenAI and Claude were tested **only with simulated answers**

</div>
<div markdown>

### Decisions that show the reasoning

- [A fact has a source and a review](../02-architecture/evidence-graph.md). A job never proves itself.
- [Nothing important happens without approval](../02-architecture/human-approved-copilot.md). There is a preview, a record and undo.
- [No automatic applications](../02-architecture/adrs/005-no-auto-apply.md). It is a product choice.

</div>
<div markdown>

### What it is made with

- React 19, TypeScript, Vite and Tailwind CSS 4
- Python, FastAPI, Pydantic and SQLite
- A Manifest V3 extension
- pytest, Playwright, axe, Pyright and CodeQL

[Architecture overview](../02-architecture/overview.md)

</div>
</div>

The technical documentation is in Portuguese.
{ .sotu-aside }

</section>

<section class="sotu-band sotu-band--sheet" id="install" markdown>

## Install

You do not need to know how to program. It takes two free programs and one command.

<p class="sotu-phone-note" data-sotu-share data-title="SotuHire" hidden>SotuHire is installed on a computer. <button type="button" class="sotu-button">Send me the link</button></p>

<div class="sotu-install" markdown>

1. **Install Python and Node.js.** [Python 3.11 or newer](https://www.python.org/downloads/) and
   [Node.js 22 or newer](https://nodejs.org/). On Windows, tick **Add python.exe to PATH** when you
   install Python.
2. **Download SotuHire.** It is a ZIP: extract it to a folder of yours.
   <br>[Download the ZIP](https://github.com/Soturine/SotuHire/releases/latest/download/SotuHire.zip){ .sotu-button .sotu-button--main }
3. **Open a terminal in the folder.** It is the one with the file `start.py`. On Windows, click the
   address bar of the folder, type `cmd` and press Enter.
4. **Type the command and press Enter.** On Linux and macOS, if `python` does not exist, use `python3`.

    ```bash
    python start.py
    ```

</div>

The first time it downloads what is missing, takes a few minutes and opens the browser already connected.
[Step by step](getting-started.md) · [Using Git and updating](getting-started.md#update) ·
[Published versions](https://github.com/Soturine/SotuHire/releases)
{ .sotu-aside }

</section>
