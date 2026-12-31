---
title: Getting started
other: 05-user-guide/getting-started/
description: From installing it to your first compared job. No account, no AI needed and no programming.
lang: en
look: guide
---

# Getting started

SotuHire runs on your own computer. Prefer to see it first? Watch the [guided tour](tour.md) or open the
[demonstration](https://soturine.github.io/SotuHire/demo/dashboard/).

## Install

1. **Install Python and Node.js.** Both are free:
   [Python 3.11 or newer](https://www.python.org/downloads/) and
   [Node.js 22 or newer](https://nodejs.org/). On Windows, tick **Add python.exe to PATH** when you install
   Python.
2. **Download SotuHire.** [Download the ZIP](https://github.com/Soturine/SotuHire/releases/latest/download/SotuHire.zip)
   and extract it to a folder of yours.
3. **Open a terminal in the folder** that contains `start.py`. On Windows, click the address bar of the folder,
   type `cmd` and press Enter.
4. **Type the command** and press Enter:

    ```bash
    python start.py
    ```

On Linux and macOS, use `python3` if `python` does not exist.

The command installs what is missing and opens the browser, already connected. The first time takes a few
minutes. Keep the terminal open; Ctrl+C closes SotuHire and your data stays.

??? note "Would you rather use Git?"

    ```bash
    git clone https://github.com/Soturine/SotuHire.git
    cd SotuHire
    python start.py
    ```

The app starts in the language of your browser. You can switch between English and Portuguese, and
between light and dark, at any time.

## Update

First create a backup in **Privacy** and close SotuHire with Ctrl+C.

- **With Git:** `git pull` and `python start.py`. Your data stays where it is.
- **With the ZIP:** extract the new version into another folder and copy the old `data` folder into it,
  replacing the one that came with it. Your Profile, resumes, applications and AI keys are there. If you
  created a `.env` file, copy it too. Run `python start.py` in the new folder, and delete the old one only
  after checking.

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
| "A porta 8787 já está em uso" | The port is taken. SotuHire may already be open at `http://127.0.0.1:5173`. |
| The extension says standalone mode | SotuHire is closed. What you save waits in the browser. |
| No score, only a request to fill in the Profile | There is no confirmed fact to compare with yet. |
| An imported PDF comes in empty | Scanned PDFs are images. Close SotuHire and run `python start.py --ocr` once to read them on your computer (about 300 MB), or use DOCX. |

Messages from the starting command are in Portuguese. Logs are in `.sotuhire/logs`.

Next: [install the browser extension](extension.md).
