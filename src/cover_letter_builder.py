"""
Cover Letter PDF generator.
Uses PyMuPDF (fitz) with embedded TrueType fonts.
Reads content from cover letter markdown files (single source of truth).
Personal info comes from .env.
"""

import glob
import os
import sys

import fitz

from src.config import load_config, build_contact_string, project_root
from src.font_manager import get_fonts
from src.parsers import parse_cover_letter_markdown
from templates.professional import cover_letter as T  # template styling constants


class CoverLetterPDFBuilder:
    def __init__(self, env):
        self.env = env
        self.doc = fitz.open()
        self.page = None
        self.y = T.MARGIN_TOP

        font_regular, font_bold, font_italic, _font_light = get_fonts()
        self.font_regular = fitz.Font(fontfile=font_regular)
        self.font_bold = fitz.Font(fontfile=font_bold)
        self.font_italic = fitz.Font(fontfile=font_italic)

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

    def _draw_line(self, y, color=T.NAVY, width=0.8):
        shape = self.page.new_shape()
        shape.draw_line((T.MARGIN_LEFT, y), (T.PAGE_WIDTH - T.MARGIN_RIGHT, y))
        shape.finish(color=color, width=width)
        shape.commit()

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

    def _write_header(self):
        """Name and contact info header — reads from .env."""
        name = self.env.get("FULL_NAME", "").upper()
        self._draw_text(name, T.MARGIN_LEFT, self.y,
                        font=self.font_bold, fontsize=T.NAME_SIZE, color=T.NAVY)
        self.y += T.NAME_SIZE + 4

        contact = build_contact_string(self.env)
        self._draw_text(contact, T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.CONTACT_SIZE, color=T.DARK_GRAY)
        self.y += T.CONTACT_SIZE + 5

        self._draw_line(self.y, color=T.NAVY, width=1.0)
        self.y += 18

    def _write_date_and_recipient(self, date, recipient_lines):
        self._draw_text(date, T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.DATE_SIZE, color=T.DARK_GRAY)
        self.y += T.DATE_SIZE * T.LINE_SPACING + 4

        for line in recipient_lines:
            self._draw_text(line, T.MARGIN_LEFT, self.y,
                            font=self.font_regular, fontsize=T.RECIPIENT_SIZE, color=T.DARK_GRAY)
            self.y += T.RECIPIENT_SIZE * T.LINE_SPACING
        self.y += 10

    def _write_body(self, paragraphs):
        for para in paragraphs:
            self._draw_wrapped(para, T.MARGIN_LEFT, fontsize=T.BODY_SIZE,
                               color=T.DARK_GRAY, font=self.font_regular)
            self.y += T.PARA_GAP

    def _write_closing(self, closing_text, name):
        self.y += 2
        self._draw_text(closing_text, T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.CLOSING_SIZE, color=T.DARK_GRAY)
        self.y += T.CLOSING_SIZE * T.LINE_SPACING + 8

        self._draw_text(name, T.MARGIN_LEFT, self.y,
                        font=self.font_bold, fontsize=T.CLOSING_SIZE, color=T.BLACK)

    def generate_letter(self, output_path, data, metadata_title):
        """Generate cover letter PDF from parsed data dict."""
        self._add_page()
        self._write_header()
        self._write_date_and_recipient(data["date"], data["recipient_lines"])

        # Salutation
        self._draw_text(data["salutation"], T.MARGIN_LEFT, self.y,
                        font=self.font_regular, fontsize=T.BODY_SIZE, color=T.DARK_GRAY)
        self.y += T.BODY_SIZE * T.LINE_SPACING + 4

        self._write_body(data["paragraphs"])
        self._write_closing(data["closing"], data["signer_name"])

        author = self.env.get("FULL_NAME", data["signer_name"])
        self.doc.set_metadata({
            "title": metadata_title,
            "author": author,
            "subject": "Cover Letter",
            "creator": "TailorMyResume (PyMuPDF)",
        })

        self.doc.save(output_path, deflate=True)
        size_kb = os.path.getsize(output_path) / 1024
        pages = len(self.doc)
        self.doc.close()
        print(f"Cover letter PDF generated: {output_path}")
        print(f"  Pages: {pages}, Size: {size_kb:.0f} KB")
        return output_path


def md_filename_to_pdf_filename(md_filename):
    """Convert 'cover_letter_netflix_messaging.md' to 'Cover_Letter_Netflix_Messaging.pdf'."""
    stem = os.path.splitext(md_filename)[0]
    return "_".join(word.capitalize() for word in stem.split("_")) + ".pdf"


def derive_metadata_title(name, md_filename):
    """Derive PDF metadata title from name and filename."""
    stem = os.path.splitext(md_filename)[0]
    variant_part = stem.replace("cover_letter_", "")
    variant = " ".join(word.capitalize() for word in variant_part.split("_"))
    return f"{name} - Cover Letter - {variant}"


def main():
    """Entry point — generates PDFs for all cover_letter_*.md files found."""
    env, prefs = load_config()
    root = project_root()

    # Search in output/ for cover letter markdown files
    search_paths = [
        os.path.join(root, "output", "**", "cover_letter*.md"),
        os.path.join(root, "output", "cover_letter_*.md"),
    ]

    md_files = []
    for pattern in search_paths:
        md_files.extend(glob.glob(pattern, recursive=True))
    md_files = sorted(set(md_files))

    if not md_files:
        print("No cover_letter*.md files found in output/.", file=sys.stderr)
        sys.exit(1)

    for md_path in md_files:
        data = parse_cover_letter_markdown(md_path)
        md_filename = os.path.basename(md_path)
        pdf_filename = md_filename_to_pdf_filename(md_filename)
        output_dir = os.path.dirname(md_path)
        output_path = os.path.join(output_dir, pdf_filename)

        name = env.get("FULL_NAME", data["signer_name"])
        metadata_title = derive_metadata_title(name, md_filename)

        builder = CoverLetterPDFBuilder(env)
        builder.generate_letter(output_path, data, metadata_title)


if __name__ == "__main__":
    main()
