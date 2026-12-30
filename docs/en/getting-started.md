---
title: Getting started
other: 05-user-guide/getting-started/
description: Install SotuHire, confirm your first facts and compare a job.
lang: en
---

# Getting started

SotuHire runs on your own computer. You need no account, no AI key and no extension.

## Install

You need [Python 3.11 or newer](https://www.python.org/downloads/),
[Node.js 22 or newer](https://nodejs.org/) and [Git](https://git-scm.com/downloads). Then, on
Windows, Linux or macOS:

```bash
git clone https://github.com/Soturine/SotuHire.git
cd SotuHire
python start.py
```

The last command installs what is missing and opens the browser, already connected. The first time
takes a few minutes. Keep the terminal open; Ctrl+C closes SotuHire and your data stays.

The app starts in the language of your browser. You can switch between English and Portuguese, and
between light and dark, at any time.

## Your first ten minutes

1. **Fill in your Profile.** Add a fact by hand, or import text, a resume or an academic CV.
2. **Confirm what is true.** Imported items are suggestions until you confirm them. Only confirmed
   facts count when a job is compared.
3. **Paste a job.** SotuHire lists what it asks for, what you can prove and what is missing.
4. **Prepare the application.** Review each suggested change to your resume, export it as PDF or
   DOCX, and apply yourself.
5. **Follow it in the Tracker.** Move the card as the process goes on.

## Read a score with care

Match shows how much of what the job asks for is covered by facts you confirmed. ATS shows how much
of the ad appears in your resume. Neither one predicts what a company will decide.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Sample data on every screen | The browser is not connected. Close SotuHire with Ctrl+C and run `python start.py` again. |
| "A porta 8787 já está em uso" | The port is taken. SotuHire may already be open at `http://localhost:5173`. |
| The extension says standalone mode | SotuHire is closed. What you save waits in the browser. |
| No score, only a request to fill in the Profile | There is no confirmed fact to compare with yet. |
| An imported PDF comes in empty | Scanned PDFs have no text. Use DOCX or paste the text. |

Messages from the starting command are in Portuguese. Logs are in `.sotuhire/logs`.

Next: [install the browser extension](extension.md).
