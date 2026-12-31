---
title: Browser extension
other: 05-user-guide/extension/
description: Save the job you are reading, even with SotuHire closed.
lang: en
look: guide
---

# Browser extension

Open a job page and click **Save job**. The extension reads title, company, location and
description, shows where each field came from and sends the job to SotuHire on your computer. It does
not apply, log in or read anything until you click.

![The extension in English and in its dark theme, with a job read from the page](../assets/screenshots/extension/popup-dark-english.png){ .sotu-popup }

## Install

1. Use the `browser-extension/` folder of the project, or extract the extension ZIP of a
   [release](https://github.com/Soturine/SotuHire/releases/latest).
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Click **Load unpacked** and choose the folder.

It needs Chromium 111 or newer. It is not in the Chrome Web Store, and Firefox and Safari are not
supported. The language follows the browser; you can change it in **Settings**.

## With SotuHire closed

You can save jobs, which wait in the browser, copy the page text and analyse public GitHub projects.

## With SotuHire open

Start it with `python start.py`, click the extension and then **Pair**. It lasts until you close the
browser, and what was waiting is sent right away. Then you can also compare the job with your
Profile, add it to the Tracker and open it in the Application Lab.

## GitHub projects

On public profiles and repositories, **SotuHire Insight** shows strengths, gaps and what could go in
your resume, and says who did the analysis and what was read. Analysing saves nothing. A saved
project counts as proof only after you confirm it.

Choose who analyses in **Settings**: rules in the browser, the AI configured in SotuHire, or your own
Gemini or OpenAI key. Your key is forgotten when the browser closes unless you choose to keep it, and
never goes to the page or to SotuHire.

## Privacy

The extension never captures passwords, cookies or hidden page data, does not solve CAPTCHAs, and
talks only to SotuHire on your computer, GitHub and the AI provider you choose.
[Full policy, in Portuguese](https://github.com/Soturine/SotuHire/blob/main/browser-extension/store/privacy-policy.md).
