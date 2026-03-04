"""
Markdown parsers for resume and cover letter files.
These parse the markdown source-of-truth files into structured data dicts
that the PDF/DOCX builders consume.
"""

import re


# ---------------------------------------------------------------------------
# Resume parser
# ---------------------------------------------------------------------------

def parse_resume_markdown(filepath):
    """Parse a resume markdown file into structured data.

    Returns a dict with keys:
        name, tagline, contact, summary, skills, jobs, projects, education
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    sections = re.split(r'\n---\n', content)

    data = {
        "name": "",
        "tagline": "",
        "contact": "",
        "summary": "",
        "skills": [],
        "jobs": [],
        "projects": [],
        "education": [],
    }

    # --- Header section (before first ---) ---
    header_section = sections[0] if sections else ""
    header_lines = [l.strip() for l in header_section.strip().split("\n") if l.strip()]

    for line in header_lines:
        if line.startswith("# "):
            data["name"] = line[2:].strip()
        elif line.startswith("**") and line.endswith("**") and "|" in line:
            data["tagline"] = line[2:-2].strip()
        elif line.startswith("[") and "](" in line:
            links = re.findall(r'\[.*?\]\((?:https?://)?(.+?)\)', line)
            data["_links"] = links
        elif "|" in line and "@" in line:
            data["_contact_parts"] = [p.strip() for p in line.split("|")]

    # Build contact string: parts + links joined with bullet separator
    parts = data.pop("_contact_parts", [])
    links = data.pop("_links", [])
    all_parts = parts + links
    data["contact"] = "  \u2022  ".join(all_parts)

    # --- Remaining sections by ## headers ---
    rest = "\n---\n".join(sections[1:]) if len(sections) > 1 else ""
    section_blocks = re.split(r'\n## ', rest)

    for block in section_blocks:
        block = block.strip()
        if not block:
            continue

        first_newline = block.find("\n")
        if first_newline == -1:
            continue
        section_title = block[:first_newline].strip()
        section_body = block[first_newline:].strip()

        if section_title == "Professional Summary":
            _parse_summary(data, section_body)
        elif section_title == "Technical Skills":
            _parse_skills(data, section_body)
        elif section_title == "Professional Experience":
            _parse_experience(data, section_body)
        elif section_title == "Personal Projects":
            _parse_projects(data, section_body)
        elif section_title == "Education":
            _parse_education(data, section_body)

    return data


def _parse_summary(data, body):
    lines = [l.strip() for l in body.split("\n") if l.strip()]
    data["summary"] = " ".join(lines)


def _parse_skills(data, body):
    for line in body.split("\n"):
        line = line.strip()
        if not line:
            continue
        m = re.match(r'\*\*(.+?):\*\*\s*(.*)', line)
        if m:
            data["skills"].append((m.group(1).strip(), m.group(2).strip()))


def _parse_experience(data, body):
    company_blocks = re.split(r'\n### ', body)

    for block in company_blocks:
        block = block.strip()
        if not block:
            continue

        lines = block.split("\n")
        first_line = lines[0].strip()

        if "\u2014" in first_line:
            parts = first_line.split("\u2014", 1)
        elif " — " in first_line:
            parts = first_line.split(" — ", 1)
        elif " - " in first_line:
            parts = first_line.split(" - ", 1)
        else:
            continue

        company = parts[0].strip()
        title = parts[1].strip() if len(parts) > 1 else ""

        job = {
            "company": company,
            "title": title,
            "location": "",
            "dates": "",
            "teams": [],
            "bullets": [],
        }

        for line in lines[1:]:
            stripped = line.strip()
            if stripped.startswith("**") and "|" in stripped:
                loc_dates = stripped.strip("*").strip()
                loc_parts = loc_dates.split("|", 1)
                job["location"] = loc_parts[0].strip()
                job["dates"] = loc_parts[1].strip() if len(loc_parts) > 1 else ""
                break

        team_blocks = re.split(r'\n#### ', block)

        if len(team_blocks) > 1:
            for tb in team_blocks[1:]:
                tb_lines = tb.strip().split("\n")
                team_name = tb_lines[0].strip()
                team_desc = ""
                team_bullets = []

                for tl in tb_lines[1:]:
                    tl_stripped = tl.strip()
                    if tl_stripped.startswith("*") and tl_stripped.endswith("*") and not tl_stripped.startswith("**"):
                        team_desc = tl_stripped.strip("*").strip()
                    elif tl_stripped.startswith("- "):
                        team_bullets.append(tl_stripped[2:].strip())

                job["teams"].append({
                    "name": team_name,
                    "desc": team_desc,
                    "bullets": team_bullets,
                })
        else:
            for line in lines:
                stripped = line.strip()
                if stripped.startswith("- "):
                    job["bullets"].append(stripped[2:].strip())

        data["jobs"].append(job)


def _parse_projects(data, body):
    project_blocks = re.split(r'\n### ', body)

    for block in project_blocks:
        block = block.strip()
        if not block:
            continue

        lines = block.split("\n")
        project = {
            "name": lines[0].strip(),
            "tech": "",
            "link": "",
            "bullets": [],
        }

        for line in lines[1:]:
            stripped = line.strip()
            if stripped.startswith("**") and stripped.endswith("**") and not stripped.startswith("- "):
                project["tech"] = stripped[2:-2].strip()
            elif stripped.startswith("[") and "](" in stripped:
                m = re.match(r'\[(.+?)\]', stripped)
                if m:
                    project["link"] = m.group(1)
            elif stripped.startswith("- "):
                project["bullets"].append(stripped[2:].strip())

        data["projects"].append(project)


def _parse_education(data, body):
    for line in body.split("\n"):
        line = line.strip()
        if not line or line == "---":
            continue
        m = re.match(r'\*\*(.+?)\*\*\s*[\u2014\u2014-]+\s*(.*)', line)
        if m:
            data["education"].append({
                "degree": m.group(1).strip(),
                "school": m.group(2).strip(),
            })


# ---------------------------------------------------------------------------
# Cover letter parser
# ---------------------------------------------------------------------------

CLOSING_PHRASES = (
    "Sincerely,", "Best regards,", "Regards,", "Warm regards,",
    "Respectfully,", "Best,", "Thank you,", "Yours truly,",
)


def parse_cover_letter_markdown(filepath):
    """Parse a cover letter markdown file into structured data.

    Returns a dict with keys:
        name, date, recipient_lines, salutation, paragraphs, closing, signer_name
    """
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f.readlines()]

    data = {
        "name": "",
        "date": "",
        "recipient_lines": [],
        "salutation": "",
        "paragraphs": [],
        "closing": "",
        "signer_name": "",
    }

    state = "HEADER"
    current_paragraph = ""

    for line in lines:
        stripped = line.strip()

        if state == "HEADER":
            if stripped.startswith("# "):
                state = "NAME"
            continue

        elif state == "NAME":
            if stripped.startswith("**") and stripped.endswith("**"):
                data["name"] = stripped[2:-2]
                state = "CONTACT"
            continue

        elif state == "CONTACT":
            if stripped and not stripped.startswith("**"):
                state = "DATE"
            continue

        elif state == "DATE":
            if stripped and stripped[0].isalpha():
                data["date"] = stripped
                state = "RECIPIENTS"
            continue

        elif state == "RECIPIENTS":
            if stripped == "---":
                state = "SALUTATION"
                continue
            if stripped:
                data["recipient_lines"].append(stripped)
            continue

        elif state == "SALUTATION":
            if stripped:
                data["salutation"] = stripped
                state = "BODY"
            continue

        elif state == "BODY":
            if stripped in CLOSING_PHRASES:
                if current_paragraph:
                    data["paragraphs"].append(current_paragraph.strip())
                    current_paragraph = ""
                data["closing"] = stripped
                state = "SIGNER"
                continue

            if stripped == "":
                if current_paragraph:
                    data["paragraphs"].append(current_paragraph.strip())
                    current_paragraph = ""
            else:
                current_paragraph = (current_paragraph + " " + stripped).strip()
            continue

        elif state == "SIGNER":
            if stripped:
                data["signer_name"] = stripped
                break

    # Validate
    for field in ("name", "date", "salutation", "closing", "signer_name"):
        if not data.get(field):
            raise ValueError(f"Failed to parse '{field}' from {filepath}")
    if not data["recipient_lines"]:
        raise ValueError(f"No recipient lines found in {filepath}")
    if not data["paragraphs"]:
        raise ValueError(f"No body paragraphs found in {filepath}")

    return data
