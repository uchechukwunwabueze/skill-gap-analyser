# Skill Gap Analyser

Upload several job descriptions, see which skills you are missing across all of them, and get project ideas to close the gaps.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then put your API key in .env
```

## Use
1. Save each job description as a `.txt` file in `jobs/`
2. Edit `my_skills.txt` with your skills
3. Run `python skillgap.py`
4. Open `report.md`

## Roadmap
- v2: normalise skill names, per-job match score
- v3: web page or AWS Lambda + S3 deployment
