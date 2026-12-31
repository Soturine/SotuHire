---
title: SotuHire
tagline: see what you can already prove for every job
other: .
description: Compare every job with what you can already prove. It runs on your computer and changes nothing without your approval.
lang: en
hide: [navigation, toc, path]
template: home.html
---

<div class="sotu-hero" markdown>
<div class="sotu-hero__words" markdown>

# See what you can already prove for every job

SotuHire keeps your career on your own computer, compares each job with facts you confirmed and
shows what is missing. Deciding and applying stay with you.

[Try it now](https://soturine.github.io/SotuHire/demo/dashboard/){ .sotu-button .sotu-button--main }
[Install](getting-started.md){ .sotu-button }
{ .sotu-actions }

</div>

<section class="sotu-sheet" data-sotu-proof aria-labelledby="example">
<p class="sotu-sheet__note">An example with a fictional job. Confirm a fact and watch the proof change.</p>
<h2 id="example">Logistics Analyst</h2>
<div class="sotu-strip" aria-hidden="true"><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="pending"></i><i data-kind="pending"></i><i data-kind="missing"></i></div>
<p class="sotu-count" role="status" data-one="{n} requirement proven" data-many="{n} requirements proven" data-of="out of {n}">3 requirements proven, out of 6</p>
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

## See it working

[Open the demonstration](https://soturine.github.io/SotuHire/demo/dashboard/) and try anything: these are the screens of the app, with fictional people
and jobs. Nothing leaves your browser. Or watch the narrated tour:

<video class="sotu-film sotu-film--tour" controls playsinline preload="none" poster="../assets/tour/tour.en.jpg" aria-label="Tour of SotuHire in English, with narration and captions">
<source src="../assets/tour/sotuhire-tour-en.mp4" type="video/mp4">
<track kind="captions" src="../assets/tour/tour.en.vtt" srclang="en" label="English" default>
<track kind="chapters" src="../assets/tour/tour.en.chapters.vtt" srclang="en" label="Chapters">
</video>

Recorded in the real app, with a fictional person. [Chapters, transcript and the 2-minute version](tour.md) ·
[Em português](../tour.md)
{ .sotu-caption }

<div class="sotu-steps" markdown>

1. **Bring what you already have.** Resume, academic CV, projects or pasted text. Everything comes
   in as a suggestion, with its source written down.
2. **Confirm what is true.** Only confirmed facts count in Match, ATS and your resume.
3. **Prepare the application.** Compare jobs, adjust the resume and see each change before you
   accept it. Sending it is up to you.

</div>

## What stays with you

| | Where it lives | Does it leave the computer? |
| --- | --- | --- |
| Profile, resumes and applications | Local database on your computer | No |
| Job comparison and ATS score | Local rules | No |
| AI help | Off until you choose a provider | Only the excerpt needed, to the provider you chose. With a model on your own computer (Ollama, LM Studio), nothing |
| Radar jobs | Public sources you turn on | Only the query to the source |

## Save jobs from the browser

<div class="sotu-split" markdown>
<div markdown>

The extension reads the open job when you click and shows where each field came from. If SotuHire is
closed, the job waits in the browser. On public GitHub repositories, it points out what could go in
your resume.

It works in Chromium and is not in the Chrome Web Store yet.

[Install the extension](extension.md){ .sotu-button }

</div>

![The extension in its dark theme with a job read from the page](../assets/screenshots/extension/popup-dark-english.png){ .sotu-popup loading=lazy }

</div>

## What it does not do

- It does not apply, log in or send messages for you.
- It does not promise a job or an ATS approval. The score shows how much of the ad is covered.
- It does not turn an AI suggestion into a fact: without your confirmation, it stays out of the resume.
- It does not sync to a cloud. The backup is a file of yours.

## Look inside

Technical documentation is in Portuguese.

- [Architecture overview](../02-architecture/overview.md): React, FastAPI and SQLite on one machine.
- [Evidence Graph](../02-architecture/evidence-graph.md): how a fact keeps its source and review.
- [Human approval](../02-architecture/human-approved-copilot.md): preview, run, record and undo.
- [Latest audit](../00-audit/2026-12-v2.4.0-ledger.md): defects found, fixes and measurements.
- [Code on GitHub](https://github.com/Soturine/SotuHire), under the Apache 2.0 licence.
