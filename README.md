# TailorMyResume

AI-powered resume and cover letter tailoring tool. Maintain a single career profile with **all** your experience, and generate tailored resumes and cover letters for each job application.

## The Problem

You have 10 projects at work but can only fit 2-3 on a resume. Different jobs need different highlights. Manually tailoring is tedious and error-prone.

## The Solution

1. **One source of truth** — `profile/career_profile.md` contains ALL your experience
2. **Tailored output** — For each job, select the most relevant experience and generate a tailored resume + cover letter
3. **Professional PDFs** — Clean, ATS-friendly PDFs with proper typography

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (fast Python package manager)

### Setup

```bash
# Clone the repo
git clone https://github.com/yourusername/TailorMyResume.git
cd TailorMyResume

# Install dependencies
uv sync

# Set up your personal info
cp .env.example .env
# Edit .env with your name, email, phone, etc.

# Create your career profile
mkdir -p profile
cp examples/career_profile_example.md profile/career_profile.md
# Edit profile/career_profile.md with your experience

# (Optional) Customize preferences
cp examples/preferences_example.yaml preferences.yaml
```

### Generate a Resume

```bash
uv run python -m src.resume_builder
# Output: output/general/resume.pdf
```

### Generate Cover Letters

```bash
# Place cover_letter.md files in output/applications/Company_Title_JobID/
uv run python -m src.cover_letter_builder
```

## Project Structure

```
TailorMyResume/
├── .env.example          # Template for personal info
├── pyproject.toml        # Dependencies (uv managed)
├── preferences.yaml      # Output preferences
├── profile/              # Your career data (gitignored)
│   └── career_profile.md
├── src/                  # Core library
│   ├── config.py         # .env + preferences loader
│   ├── font_manager.py   # System font detection + fallback
│   ├── parsers.py        # Markdown parsers
│   ├── resume_builder.py
│   └── cover_letter_builder.py
├── templates/            # Styling templates
│   └── professional/
├── assets/fonts/         # Bundled Inter fonts (fallback)
├── output/               # Generated documents (gitignored)
│   ├── general/
│   └── applications/
└── examples/             # Example files for new users
```

## How It Works

### Career Profile Format

Your `profile/career_profile.md` follows a structured markdown format:

```markdown
# Your Name
**Your Title | Your Specialty**
Location | email | phone
[LinkedIn](url) | [GitHub](url)
---
## Professional Summary
...
## Technical Skills
**Category:** skill1, skill2, ...
## Professional Experience
### Company — Title
**Location | Dates**
#### Team Name | Date Range
- Bullet with **bold metrics**
## Personal Projects
### Project Name
**Tech Stack**
- Bullet points
## Education
**Degree** — School
```

Use `**bold**` markers in bullet points for metrics and key terms — they render as bold in the PDF.

### Fonts

- **Windows**: Uses system Calibri automatically
- **macOS/Linux**: Falls back to bundled Inter fonts in `assets/fonts/`

## Privacy

Your personal data never touches git:

- `.env` — personal info (gitignored)
- `profile/` — career data (gitignored)
- `output/` — generated documents (gitignored)

Only templates, examples, and code are committed.

## License

MIT
