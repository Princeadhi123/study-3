# Educator review — quick guide

Thank you for helping with this review. You will read scripted assessment
records (these are **not real learners**) and judge the quality of feedback
prepared for them. Everything runs locally on your computer; nothing you do
is uploaded anywhere.

## What the review involves

- **Cases 01–54**, each showing one learner's assessment record and two
  feedback drafts, masked as **Draft A** and **Draft B**. The draft sources
  are hidden; please rate each draft on its own merits.
- For each case you will: rate both drafts, choose between them, compare
  their worked examples, judge which items the system selected for review
  and practice, and say whether you would have chosen the same ones.
- A final **Graph** tab, completed **once** (not per case), where you check
  how assessment items are grouped and whether proposed links between them
  make sense.

**Please prioritize cases 01–12 plus the Graph tab** — that is the core
dataset, roughly 3 hours of careful work. Cases 13 onward are valuable but
optional. You can spread the review over several sittings; your progress is
saved on your own computer.

## Setup (once, about 10 minutes)

1. Install Python from <https://www.python.org/downloads/> if you do not
   have it. On Windows, tick **"Add python.exe to PATH"** in the installer.
   Any Python 3.10 or newer works.
2. Unzip this package somewhere convenient.
3. Open PowerShell (Windows) or a terminal (Mac/Linux) **in the unzipped
   folder** and run:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-educator-study.txt
   .\.venv\Scripts\python.exe -m streamlit run educator_study_app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
   ```

   On Mac/Linux, replace the last two commands with:

   ```sh
   .venv/bin/python -m pip install -r requirements-educator-study.txt
   .venv/bin/python -m streamlit run educator_study_app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
   ```

   If `py -3.13` is not found, use `py -3` or the full path to your Python
   installation. The second command downloads the Streamlit library (the
   only step needing internet). After that everything runs offline.

4. Your browser opens the review app at `http://127.0.0.1:8501`.

## Reviewing

1. **Select your own first name in the Reviewer box** (Antti or Jo, the one
   agreed with the researcher — not the other person's). This matters: the
   draft order is counterbalanced by reviewer name.
2. Work through cases in order. **Press "Save responses and keep progress"
   before leaving each case** — partial answers are fine and welcome.
3. You can close the app at any time. To resume, start it again with the
   same command and select the same name; it jumps to your first unfinished
   case. **Please use one computer only** — progress is stored on the
   machine where you entered it.
4. A case is marked complete when all its questions are answered, but you
   do not need to complete everything — answer what you can.

## When you are done

Click **"Download responses JSON"** in the sidebar and email that file back
to the researcher. That file is all that is needed — it contains your
answers but no assessment content.

## Confidentiality

The package contains original assessment items and answer keys that are
confidential research material. Please do not forward the package, post it
anywhere, or upload it to public cloud services. The responses JSON you
return contains only your judgments, not the items.

## Problems?

The app works in any modern browser. If the page ever freezes or crashes in
Chrome in particular, simply open the same address in a different browser —
your progress is unaffected either way.

If anything does not work — installation errors, the app does not start,
something looks wrong in a case — contact the researcher who sent you this
package rather than spending time debugging. A screenshot helps.
