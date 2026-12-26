"""P38 — render docs/build_guide.md as docs/build_guide.pdf.

A small markdown renderer (headings, bold, numbered lists, bullets,
plain paragraphs, inline `code` in monospace) — enough for the guide,
and it keeps the PDF and the .md in step: edit the .md, re-run this
script, the PDF follows. Every number in the guide comes from the
.md text itself, which was written from outputs/dashboard_summary.json.

Usage:  python3 src/build_guide.py
Output: docs/build_guide.pdf
"""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer)

ROOT = Path(__file__).resolve().parent.parent
GUIDE_MD = ROOT / "docs" / "build_guide.md"
GUIDE_PDF = ROOT / "docs" / "build_guide.pdf"

NAVY = colors.HexColor("#1F4E79")
GREY = colors.HexColor("#595959")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=NAVY,
                    fontSize=17, spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=NAVY,
                    fontSize=13, spaceBefore=8, spaceAfter=4)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10,
                      leading=14, spaceAfter=4)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=12,
                        bulletIndent=4, spaceAfter=2)
SMALL = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=9,
                       leading=12, textColor=GREY)


def inline(text):
    """**bold** -> <b>, `code` -> <font face=Courier>."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`",
                  r'<font face="Courier" size="9">\1</font>', text)
    return text


def main():
    lines = GUIDE_MD.read_text().splitlines()
    story = []
    buf = []

    def flush():
        if buf:
            story.append(Paragraph(inline(" ".join(buf)), BODY))
            buf.clear()

    in_code = False
    for raw in lines:
        if raw.strip().startswith("```"):
            flush()
            in_code = not in_code
            continue
        if in_code:
            story.append(Paragraph(
                '<font face="Courier" size="9">'
                + raw.strip().replace("&", "&amp;").replace("<", "&lt;")
                + "</font>", BODY))
            continue
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("# "):
            flush()
            story.append(Paragraph(inline(line[2:]), H1))
        elif line.startswith("## "):
            flush()
            story.append(Paragraph(inline(line[3:]), H2))
        elif re.match(r"^\d+\.\s", line):
            flush()
            story.append(Paragraph(inline(line), BULLET,
                                   bulletText="•"))
        elif line.startswith("- "):
            flush()
            story.append(Paragraph(inline(line[2:]), BULLET,
                                   bulletText="•"))
        else:
            buf.append(line)
    flush()

    doc = SimpleDocTemplate(str(GUIDE_PDF), pagesize=A4,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title="P38 — Power BI Build Guide (SAMPLE)",
                            author="Ravi Traders — SAMPLE delivery")
    doc.build(story)
    print(f"wrote {GUIDE_PDF}")


if __name__ == "__main__":
    main()
