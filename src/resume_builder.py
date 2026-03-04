"""
Resume PDF generator.
Uses PyMuPDF (fitz) with embedded TrueType fonts.
Supports **inline bold** markers in bullet text.
Reads content from markdown (single source of truth) and personal info from .env.
"""

import os
import re
import sys

import fitz

from src.config import load_config, build_contact_string, project_root
from src.font_manager import get_fonts
from src.parsers import parse_resume_markdown
from templates.professional import resume as T  # template styling constants


class ResumePDFBuilder:
    def __init__(self, data, env):
        self.data = data
        self.env = env
        self.doc = fitz.open()
        self.page = None
        self.y = T.MARGIN_TOP

        # Load fonts via font manager
        font_regular, font_bold, font_italic, font_light = get_fonts()
        self.font_regular = fitz.Font(fontfile=font_regular)
        self.font_bold = fitz.Font(fontfile=font_bold)
        self.font_italic = fitz.Font(fontfile=font_italic)
        self.font_light = fitz.Font(fontfile=font_light)

        self._add_page()

    # ---- Low-level drawing helpers ----

    def _add_page(self):
        self.page = self.doc.new_page(width=T.PAGE_WIDTH, height=T.PAGE_HEIGHT)
        self.y = T.MARGIN_TOP

    def _check_space(self, needed):
        if self.y + needed > T.PAGE_HEIGHT - T.MARGIN_BOTTOM:
            self._add_page()
            return True
        return False

    def _draw_text(self, text, x, y, font=None, fontsize=10, color=T.BLACK):
        if font is None:
            font = self.font_regular
        tw = fitz.TextWriter(self.page.rect)
        tw.append((x, y), text, font=font, fontsize=fontsize)
        tw.write_text(self.page, color=color)
        return font.text_length(text, fontsize=fontsize)

    def _draw_line(self, y=None, color=T.LINE_GRAY, width=0.5):
        if y is None:
            y = self.y
        shape = self.page.new_shape()
        shape.draw_line((T.MARGIN_LEFT, y), (T.PAGE_WIDTH - T.MARGIN_RIGHT, y))
        shape.finish(color=color, width=width)
        shape.commit()

    # ---- Rich text (** bold **) support ----

    def _parse_rich_segments(self, text):
        """Parse text with **bold** markers into [(text, is_bold), ...]"""
        segments = []
        parts = re.split(r'(\*\*.*?\*\*)', text)
        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                segments.append((part[2:-2], True))
            elif part:
                segments.append((part, False))
        return segments

    def _wrap_rich_text(self, text, fontsize, max_width):
        """Word-wrap rich text into lines of [(word, is_bold), ...]."""
        segments = self._parse_rich_segments(text)
        font_r = self.font_regular
        font_b = self.font_bold

        words = []
        for seg_text, is_bold in segments:
            for w in seg_text.split():
                words.append((w, is_bold))

        lines = []
        current_line = []
        current_width = 0

        for word, is_bold in words:
            font = font_b if is_bold else font_r
            w_width = font.text_length(word, fontsize=fontsize)
            space_width = font_r.text_length(" ", fontsize=fontsize) if current_line else 0

            if current_width + space_width + w_width <= max_width:
                current_line.append((word, is_bold))
                current_width += space_width + w_width
            else:
                if current_line:
                    lines.append(current_line)
                current_line = [(word, is_bold)]
                current_width = w_width

        if current_line:
            lines.append(current_line)
        return lines

    def _draw_rich_line(self, word_segments, x, y, fontsize, color=T.DARK_GRAY):
        cursor_x = x
        space_w = self.font_regular.text_length(" ", fontsize=fontsize)

        for i, (word, is_bold) in enumerate(word_segments):
            font = self.font_bold if is_bold else self.font_regular
            c = T.BLACK if is_bold else color
            self._draw_text(word, cursor_x, y, font=font, fontsize=fontsize, color=c)
            cursor_x += font.text_length(word, fontsize=fontsize)
            if i < len(word_segments) - 1:
                cursor_x += space_w

    def _draw_rich_wrapped(self, text, x, fontsize=T.BODY_SIZE, color=T.DARK_GRAY, max_width=None):
        if max_width is None:
            max_width = T.CONTENT_WIDTH - (x - T.MARGIN_LEFT)

        lines = self._wrap_rich_text(text, fontsize, max_width)
        lh = fontsize * T.LINE_SPACING

        for line_words in lines:
            self._check_space(lh)
            self._draw_rich_line(line_words, x, self.y, fontsize, color)
            self.y += lh

    def _draw_wrapped(self, text, x, fontsize=10, color=T.BLACK, font=None, max_width=None):
        if font is None:
            font = self.font_regular
        if max_width is None:
            max_width = T.CONTENT_WIDTH - (x - T.MARGIN_LEFT)

        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip() if current else word
            if font.text_length(test, fontsize=fontsize) <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        lh = fontsize * T.LINE_SPACING
        for line in lines:
            self._check_space(lh)
            self._draw_text(line, x, self.y, font=font, fontsize=fontsize, color=color)
            self.y += lh

    def _draw_bullet(self, text, indent=T.BULLET_INDENT, fontsize=T.BODY_SIZE):
        bullet_x = T.MARGIN_LEFT + indent
        text_x = T.MARGIN_LEFT + T.BULLET_TEXT_INDENT
        max_w = T.CONTENT_WIDTH - T.BULLET_TEXT_INDENT

        self._check_space(fontsize * T.LINE_SPACING)
        self._draw_text("\u2022", bullet_x, self.y, font=self.font_regular,
                        fontsize=fontsize, color=T.DARK_GRAY)

        lines = self._wrap_rich_text(text, fontsize, max_w)
        lh = fontsize * T.LINE_SPACING

        for line_words in lines:
            self._check_space(lh)
            self._draw_rich_line(line_words, text_x, self.y, fontsize, T.DARK_GRAY)
            self.y += lh

        self.y += 1.5

    def _section_header(self, title):
        self._check_space(T.SECTION_HEADER_SIZE * 2 + 8)
        self.y += T.SECTION_GAP
        self._draw_text(title.upper(), T.MARGIN_LEFT, self.y,
                        font=self.font_bold, fontsize=T.SECTION_HEADER_SIZE, color=T.NAVY)
        self.y += 4
        self._draw_line(self.y, color=T.NAVY, width=0.9)
        self.y += 8

    # ---- Resume sections ----

    def write_header(self):
        d = self.data
        name = self.env.get("FULL_NAME", d["name"]).upper()
        self._draw_text(name, T.MARGIN_LEFT, self.y,
                        font=self.font_bold, fontsize=T.NAME_SIZE, color=T.NAVY)
        self.y += T.NAME_SIZE + 3

        tagline = d["tagline"].replace("|", " | ")
        tagline = re.sub(r'\s*\|\s*', '  |  ', tagline)
        self._draw_text(tagline, T.MARGIN_LEFT, self.y, font=self.font_regular,
                        fontsize=T.TAGLINE_SIZE, color=T.MED_GRAY)
        self.y += T.TAGLINE_SIZE + 6

        contact = build_contact_string(self.env)
        self._draw_text(contact, T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.CONTACT_SIZE, color=T.DARK_GRAY)
        self.y += T.CONTACT_SIZE + 5

        self._draw_line(self.y, color=T.NAVY, width=1.2)
        self.y += 6

    def write_summary(self):
        self._section_header("Professional Summary")
        self._draw_rich_wrapped(self.data["summary"], T.MARGIN_LEFT,
                                fontsize=T.BODY_SIZE, color=T.DARK_GRAY)

    def write_skills(self):
        self._section_header("Technical Skills")

        for label, value in self.data["skills"]:
            lh = T.SKILL_VALUE_SIZE * T.LINE_SPACING
            self._check_space(lh)

            self._draw_text(f"{label}:", T.MARGIN_LEFT, self.y,
                            font=self.font_bold, fontsize=T.SKILL_LABEL_SIZE, color=T.BLACK)

            val_x = T.MARGIN_LEFT + T.SKILL_LABEL_WIDTH
            val_max = T.CONTENT_WIDTH - T.SKILL_LABEL_WIDTH
            self._draw_wrapped(value, val_x, fontsize=T.SKILL_VALUE_SIZE,
                               color=T.DARK_GRAY, font=self.font_regular, max_width=val_max)

    def _write_job(self, job):
        self._check_space(40)
        self.y += 4

        w = self._draw_text(job["company"], T.MARGIN_LEFT, self.y,
                            font=self.font_bold, fontsize=T.COMPANY_SIZE, color=T.BLACK)
        self._draw_text(f"  \u2014  {job['title']}", T.MARGIN_LEFT + w, self.y,
                        font=self.font_regular, fontsize=T.COMPANY_SIZE, color=T.DARK_GRAY)
        self.y += T.COMPANY_SIZE * T.LINE_SPACING

        self._draw_text(f"{job['location']}  |  {job['dates']}", T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.TEAM_SIZE, color=T.MED_GRAY)
        self.y += T.TEAM_SIZE * T.LINE_SPACING + 2

        if job["teams"]:
            for team in job["teams"]:
                self._check_space(30)
                self.y += 3
                self._draw_text(team["name"], T.MARGIN_LEFT, self.y,
                                font=self.font_bold, fontsize=T.TEAM_SIZE, color=T.NAVY)
                self.y += T.TEAM_SIZE * T.LINE_SPACING

                if team["desc"]:
                    self._draw_text(team["desc"], T.MARGIN_LEFT, self.y,
                                    font=self.font_italic, fontsize=T.TEAM_DESC_SIZE,
                                    color=T.MED_GRAY)
                    self.y += T.TEAM_DESC_SIZE * T.LINE_SPACING + 2

                for bullet in team["bullets"]:
                    self._draw_bullet(bullet)

        if job["bullets"]:
            for bullet in job["bullets"]:
                self._draw_bullet(bullet)

    def write_experience(self):
        self._section_header("Professional Experience")
        for job in self.data["jobs"]:
            self._write_job(job)

    def _write_project(self, project, is_first=True):
        self._check_space(50)
        self.y += 2 if is_first else 6

        self._draw_text(project["name"], T.MARGIN_LEFT, self.y,
                        font=self.font_bold, fontsize=T.PROJECT_TITLE_SIZE, color=T.BLACK)
        self.y += T.PROJECT_TITLE_SIZE * T.LINE_SPACING

        if project["tech"]:
            self._draw_text(project["tech"], T.MARGIN_LEFT, self.y,
                            font=self.font_regular, fontsize=T.PROJECT_TECH_SIZE,
                            color=T.MED_GRAY)
            self.y += T.PROJECT_TECH_SIZE * T.LINE_SPACING

        if project["link"]:
            self._draw_text(project["link"], T.MARGIN_LEFT, self.y,
                            font=self.font_regular, fontsize=T.PROJECT_TECH_SIZE, color=T.NAVY)
            self.y += T.PROJECT_TECH_SIZE * T.LINE_SPACING + 2

        for bullet in project["bullets"]:
            self._draw_bullet(bullet)

    def write_projects(self):
        self._section_header("Personal Projects")
        for i, project in enumerate(self.data["projects"]):
            self._write_project(project, is_first=(i == 0))

    def write_education(self):
        self._section_header("Education")

        for i, edu in enumerate(self.data["education"]):
            self._check_space(30)
            self._draw_text(edu["degree"], T.MARGIN_LEFT, self.y,
                            font=self.font_bold, fontsize=T.EDU_SIZE, color=T.BLACK)
            w = self.font_bold.text_length(edu["degree"], fontsize=T.EDU_SIZE)
            self._draw_text(f"  \u2014  {edu['school']}",
                            T.MARGIN_LEFT + w, self.y, font=self.font_regular,
                            fontsize=T.EDU_SIZE, color=T.DARK_GRAY)
            self.y += T.EDU_SIZE * T.LINE_SPACING + (2 if i < len(self.data["education"]) - 1 else 0)

    def build(self, output_path):
        """Build the resume PDF and save to output_path."""
        self.write_header()
        self.write_summary()
        self.write_skills()
        self.write_experience()
        self.write_projects()
        self.write_education()

        name = self.env.get("FULL_NAME", self.data["name"])
        self.doc.set_metadata({
            "title": f"{name} - Resume",
            "author": name,
            "subject": "Professional Resume",
            "creator": "TailorMyResume (PyMuPDF)",
        })

        self.doc.save(output_path, deflate=True)
        pages = len(self.doc)
        self.doc.close()

        size_kb = os.path.getsize(output_path) / 1024
        print(f"Resume PDF generated: {output_path}")
        print(f"  Pages: {pages}, Size: {size_kb:.0f} KB")
        return output_path


def main():
    """Entry point for `uv run python -m src.resume_builder`."""
    env, prefs = load_config()
    root = project_root()

    # Find resume markdown
    resume_md = os.path.join(root, "profile", "career_profile.md")
    if not os.path.exists(resume_md):
        # Also try output/general/resume.md for pre-generated resumes
        resume_md_alt = os.path.join(root, "output", "general", "resume.md")
        if os.path.exists(resume_md_alt):
            resume_md = resume_md_alt
        else:
            print(
                f"ERROR: No resume markdown found.\n"
                f"  Expected: {resume_md}\n"
                f"  Create profile/career_profile.md from examples/career_profile_example.md",
                file=sys.stderr,
            )
            sys.exit(1)

    data = parse_resume_markdown(resume_md)
    output_path = os.path.join(root, "output", "general", "resume.pdf")

    builder = ResumePDFBuilder(data, env)
    builder.build(output_path)


if __name__ == "__main__":
    main()
