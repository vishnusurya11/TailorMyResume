# TailorMyResume — Claude Code Instructions

## Project Overview

This tool generates tailored resumes and cover letters for job applications.

- **Career profile**: `profile/career_profile.md` is the source of truth (ALL experience)
- **Personal info**: `.env` file (never commit this)
- **Output**: `output/` folder (gitignored)
- **Package manager**: `uv` — use `uv run` to execute scripts, `uv sync` to install deps

## Key Commands

```bash
uv run python -m src.resume_builder          # Generate resume PDF
uv run python -m src.cover_letter_builder     # Generate cover letter PDFs
```

## Workflow: Applying to a Job

When the user says "apply to [job URL]" or provides a job description:

1. **Fetch the job description** from the URL (or accept pasted text)
2. **Save the JD** to `output/applications/{Company}_{Title}_{JobID}/job_description.md`
3. **Read** `profile/career_profile.md` and `.env`
4. **Analyze** the JD — identify key skills, technologies, qualifications
5. **Select** the most relevant experience, projects, and skills from the career profile
6. **Ask the user** to confirm the selection and any adjustments
7. **Generate** tailored `resume.md` and `cover_letter.md` in the application folder
8. **Run** the PDF generators to create final output
9. **Report** what was generated and where

## Workflow: General Resume

When the user says "generate general resume":

1. Read career profile and select strongest/broadest experience
2. Generate to `output/general/`

## File Conventions

- Application folders: `Company_JobTitle_JobID` (e.g., `Netflix_DataEngineerL5_JR38541`)
- Resume markdown supports `**bold**` markers for inline bold in PDFs
- Cover letter markdown follows the format in `examples/`
- Never commit personal info (`.env`, `profile/`, `output/`)
- Directories are auto-created at runtime — no manual mkdir needed

## Architecture

```
src/config.py          → Loads .env + preferences.yaml
src/font_manager.py    → System font detection + bundled fallback
src/parsers.py         → Markdown parsers (resume + cover letter)
src/resume_builder.py  → ResumePDFBuilder class
src/cover_letter_builder.py → CoverLetterPDFBuilder class
templates/professional/ → Styling constants (colors, fonts, spacing)
```
