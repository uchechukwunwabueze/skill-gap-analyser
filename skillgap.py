"""Skill Gap Analyser v1

Reads job descriptions (.txt) from a folder, extracts the skills each one asks for,
compares them with your skills, and writes a report with your biggest gaps and
project ideas to close them.

Usage:
    python skillgap.py                      # uses ./jobs and my_skills.txt
    python skillgap.py --jobs other_folder --skills my_skills.txt --out report.md
"""

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()  # loads GEMINI_API_KEY from .env (never commit .env)

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODEL = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-3.8-flash")
BUSY_SIGNS = ("503", "504", "429", "404", "UNAVAILABLE", "DEADLINE", "RESOURCE_EXHAUSTED", "NOT_FOUND")
client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=120_000),  # give up after 2 minutes
)


def ask(prompt: str, max_tokens: int = 1500) -> str:
    """Send one prompt to Gemini and return the text reply.

    If Gemini is busy, wait and try again, then switch to a backup model.
    """
    models_to_try = [MODEL, MODEL, FALLBACK_MODEL, FALLBACK_MODEL, FALLBACK_MODEL]
    for attempt, model in enumerate(models_to_try, start=1):
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            time.sleep(7)  # free tier allows about 10 requests a minute, so we pause
            return response.text or ""
        except Exception as error:
            busy = any(sign in str(error) for sign in BUSY_SIGNS)
            if not busy or attempt == len(models_to_try):
                sys.exit(
                    f"\nGemini request failed (model: {model}).\n"
                    f"Reason: {error}\n"
                    "Check: 1) GEMINI_API_KEY in .env, 2) the model name, 3) your internet."
                )
            wait = 10 * attempt
            print(f"  {model} is busy (try {attempt}/{len(models_to_try)}). Waiting {wait}s...")
            time.sleep(wait)
    return ""


def parse_json_list(text: str) -> list[str]:
    """Parse a JSON list from the model reply, ignoring any code fences."""
    cleaned = text.replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return []
    return [str(item).strip().lower() for item in data if str(item).strip()]


def extract_skills(job_text: str) -> list[str]:
    """Ask the model for the skills a job description requires."""
    prompt = (
        "Extract the technical skills, tools, technologies, certifications and key "
        "knowledge areas required or preferred in this job description.\n"
        "Rules:\n"
        "- Return ONLY a JSON list of strings, nothing else.\n"
        "- Use short, standard, lowercase names (e.g. 'aws', 'python', 'terraform', "
        "'iam', 'siem', 'ci/cd'). Use one name for one skill.\n"
        "- Skip soft skills and generic phrases.\n\n"
        f"Job description:\n{job_text}"
    )
    return parse_json_list(ask(prompt))


def load_my_skills(path: Path) -> set[str]:
    """Read your skills, one per line (or comma separated)."""
    text = path.read_text(encoding="utf-8")
    skills = set()
    for line in text.splitlines():
        for part in line.split(","):
            part = part.strip().lower()
            if part and not part.startswith("#"):
                skills.add(part)
    return skills


def have_skill(skill: str, my_skills: set[str]) -> bool:
    """Loose match: exact, or one name contained in the other."""
    return any(skill == s or skill in s or s in skill for s in my_skills)


def suggest_projects(gaps: list[str], my_skills: set[str]) -> str:
    """Ask the model for projects that close several gaps at once."""
    prompt = (
        "I am a second-year computer science student. My current skills: "
        f"{', '.join(sorted(my_skills))}.\n"
        f"My biggest skill gaps for the jobs I want, most common first: {', '.join(gaps)}.\n\n"
        "Suggest 3 portfolio projects, in the order I should do them. Each project "
        "should close several gaps at once.\n"
        "For each, give: a title, which gaps it covers, 3-5 concrete steps, and a rough "
        "time estimate. Keep it practical and free or low-cost. Use Markdown."
    )
    return ask(prompt, max_tokens=2000)


def main() -> None:
    parser = argparse.ArgumentParser(description="Skill Gap Analyser")
    parser.add_argument("--jobs", default="jobs", help="folder of job description .txt files")
    parser.add_argument("--skills", default="my_skills.txt", help="file listing your skills")
    parser.add_argument("--out", default="report.md", help="report file to write")
    parser.add_argument("--top", type=int, default=10, help="how many gaps to build projects for")
    args = parser.parse_args()

    jobs_dir, skills_file = Path(args.jobs), Path(args.skills)
    if not jobs_dir.is_dir() or not skills_file.is_file():
        sys.exit("Need a jobs/ folder with .txt files and a my_skills.txt file.")

    job_files = sorted(jobs_dir.glob("*.txt"))
    if not job_files:
        sys.exit(f"No .txt files found in {jobs_dir}/")

    my_skills = load_my_skills(skills_file)

    # 1. Extract skills per job
    counts: Counter[str] = Counter()
    for job_file in job_files:
        print(f"Reading {job_file.name}...")
        skills = set(extract_skills(job_file.read_text(encoding="utf-8")))
        counts.update(skills)  # a set, so each skill counts once per job

    # 2. Rank by how many jobs ask for each skill
    ranked = counts.most_common()
    gaps = [(s, n) for s, n in ranked if not have_skill(s, my_skills)]
    strengths = [(s, n) for s, n in ranked if have_skill(s, my_skills)]

    # 3. Project suggestions for the top gaps
    top_gaps = [s for s, _ in gaps[: args.top]]
    projects = suggest_projects(top_gaps, my_skills) if top_gaps else "No gaps found."

    # 4. Write the report
    total = len(job_files)
    lines = [f"# Skill Gap Report ({total} jobs analysed)\n"]
    lines.append("## Skills you are missing (most requested first)\n")
    lines.append("| Skill | Jobs asking | % of jobs |")
    lines.append("|---|---|---|")
    for skill, n in gaps:
        lines.append(f"| {skill} | {n}/{total} | {n * 100 // total}% |")
    lines.append("\n## Skills you already have that these jobs want\n")
    for skill, n in strengths:
        lines.append(f"- {skill} ({n}/{total} jobs)")
    lines.append("\n## Suggested projects\n")
    lines.append(projects)

    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"\nDone. Report written to {args.out}")


if __name__ == "__main__":
    main()
