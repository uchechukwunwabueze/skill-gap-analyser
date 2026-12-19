# Skill Gap Analyser

A Python command-line tool that reads several job postings, finds the skills employers ask for most often, and shows which ones I'm still missing.

## Why I built it

I was comparing lots of job postings by hand and wanted to find common ground quickly: what do *all* of these employers want, even if it's just one important skill or one project? Instead of reading each posting separately, I save each one as a text file, run the tool, and get a ranked list of skills with project ideas to close the gaps.

## How it works

1. Reads every `.txt` job posting in a folder (one posting per file).
2. Sends each posting to the Gemini API, which returns the skills and tools it asks for.
3. Plain Python counts how many postings ask for each skill (a skill counts once per posting).
4. Compares the results with my own skills in `my_skills.txt`.
5. Asks Gemini for 3 portfolio projects that cover the biggest gaps.
6. Writes everything to `report.md`.

The AI only does the reading. The counting and comparing is done in code, so the ranking is repeatable.

## Example output

From a run on 8 cloud security postings (skill names only):

| Skill | Postings asking |
|---|---|
| iam | 5/8 |
| siem | 4/8 |
| ci/cd | 4/8 |
| devsecops | 4/8 |
| iso 27001 | 4/8 |
| terraform | 3/8 |
| aws | 3/8 |

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate           # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

1. Get a free API key from [Google AI Studio](https://aistudio.google.com).
2. Copy `.env.example` to `.env` and put your key after `GEMINI_API_KEY=`.
3. Never commit `.env`. It is listed in `.gitignore`.

## Usage

1. Save each job posting as a `.txt` file in a `jobs/` folder.
2. List your skills in `my_skills.txt`, one per line.
3. Run:

```bash
python skillgap.py
python skillgap.py --jobs jobs-senior --out report-senior.md   # other folder, own report
```

Keep different kinds of jobs (and different levels) in separate folders so the results don't get mixed.

## Known limitations

- The same skill can appear under different names (e.g. "iam" and "identity and access management"), so counts can be split.
- Skill matching against my own skills is basic text matching.
- Free-tier Gemini models can be busy, so the tool retries and switches to a backup model.
- Job postings are not included in this repo.

## What's next

- Compare postings across **different tech fields** (e.g. cloud security, software engineering, data) to find the one or two skills and project types that every field wants from candidates.
- Merge duplicate skill names.
- Separate "required" from "nice to have" skills.
- Read postings directly from links where a site allows it.
- Save dated reports to track how my gaps shrink over time.
