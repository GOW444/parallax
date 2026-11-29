"""Export report/A3_report.md to report/A3_report.docx with python-docx.

Handles exactly the markdown subset that src/report.py writes: #/##/### headings,
paragraphs with **bold** and *italic*, "- " bullets, "> " quote blocks (inferences),
pipe tables and ![..](path) images, plus two layout markers, `<!-- pagebreak -->` and
`<!-- toc -->`. Anything else is written as plain text, so nothing is silently dropped.

Layout rules (A3 report spec): a figure is at most MAX_FIGURE_HEIGHT tall and stays on the
same page as its caption; a table stays on one page with its caption; an inference box is
shaded and kept together; the header carries the report name and the page number.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image

from src.report import REPORT_DIR, REPORT_MD

DOCX_PATH = REPORT_DIR / "A3_report.docx"
IMAGE_WIDTH = Cm(16)  # full text width
MAX_FIGURE_HEIGHT = Inches(4.2)  # taller figures are narrowed so a page holds text as well
FULL_WIDTH_FIGURES = {"workflow.png"}  # the workflow diagram always gets the full width
LONG_TABLE_ROWS = 20  # tables longer than this may break across pages
HEADER_TEXT = "DAS732 A3 — The Energy Transition, Unrolled"
BOX_FILL = "EEF3F8"  # inference box background (light blue-grey)
BOX_EDGE = "1F3A5F"  # inference box left edge
INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def typography(text: str) -> str:
    """ASCII stand-ins that the generators write become the proper symbols in the docx."""
    text = re.sub(r"\s*->\s*", " → ", text)
    text = text.replace("+/-", "±").replace("+-", "±")
    text = text.replace(">=", "≥").replace("<=", "≤")
    return re.sub(r"\brho\b", "ρ", text)


def _add_runs(paragraph, text: str) -> None:
    """Add text to a paragraph, turning **bold**, *italic* and `code` into styled runs."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(typography(part[2:-2])).bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            paragraph.add_run(typography(part[1:-1])).italic = True
        else:
            paragraph.add_run(typography(part))


def _shade(cell, hex_fill: str) -> None:
    props = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), hex_fill)
    props.append(shading)


def _box_paragraph(paragraph) -> None:
    """Give a paragraph the inference-box look: pale fill and a dark left edge."""
    props = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for key, value in (("val", "single"), ("sz", "18"), ("space", "6"), ("color", BOX_EDGE)):
        left.set(qn(f"w:{key}"), value)
    border.append(left)
    props.append(border)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), BOX_FILL)
    props.append(shading)


def _add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    """A Word field (PAGE, TOC): Word fills it in when the document is opened or updated."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, text, end):
        run._r.append(element)


def _add_table(doc, rows: list[list[str]]) -> None:
    header, body = rows[0], rows[1:]
    table = doc.add_table(rows=1 + len(body), cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    keep_together = len(body) <= LONG_TABLE_ROWS
    for r, values in enumerate([header] + body):
        row = table.rows[r]
        cant_split = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(cant_split)
        for c, value in enumerate(values):
            cell = table.cell(r, c)
            cell.text = ""
            para = cell.paragraphs[0]
            _add_runs(para, value)
            para.paragraph_format.space_after = Pt(0)
            if keep_together and r < len(body):
                para.paragraph_format.keep_with_next = True
            for run in para.runs:
                run.font.size = Pt(8.5)
                if r == 0:
                    run.bold = True
            if r == 0:
                _shade(cell, "D9E2F3")
    doc.add_paragraph()


def _split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _picture_width(path: Path):
    """Full width, or narrower when the figure would be taller than MAX_FIGURE_HEIGHT."""
    if path.name in FULL_WIDTH_FIGURES:
        return IMAGE_WIDTH
    with Image.open(path) as image:
        aspect = image.width / image.height
    return min(IMAGE_WIDTH, int(MAX_FIGURE_HEIGHT * aspect))


def _set_up_page(doc) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = 1.1
    for section in doc.sections:
        section.left_margin = section.right_margin = Cm(2.2)
        section.top_margin = section.bottom_margin = Cm(2.5)
        section.different_first_page_header_footer = True  # no header on the cover
        header = section.header.paragraphs[0]
        usable = section.page_width - section.left_margin - section.right_margin
        header.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
        run = header.add_run(HEADER_TEXT + "\t")
        run.font.size = Pt(9)
        _add_field(header, "PAGE", "1")
        for r in header.runs:
            r.font.size = Pt(9)
    # Ask Word to fill the contents field when the file is opened. The element has a fixed place
    # in settings.xml (before these later ones); a wrong order can make Word report a corrupt file.
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings = doc.settings.element
    later = (
        "w:hdrShapeDefaults",
        "w:footnotePr",
        "w:endnotePr",
        "w:compat",
        "w:docVars",
        "w:rsids",
    )
    anchor = next((e for e in (settings.find(qn(t)) for t in later) if e is not None), None)
    if anchor is not None:
        anchor.addprevious(update)
    else:
        settings.append(update)


def export(md_path: Path = REPORT_MD, out_path: Path = DOCX_PATH) -> Path:
    doc = Document()
    _set_up_page(doc)

    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.strip() == "<!-- pagebreak -->":
            doc.add_page_break()
            i += 1
            continue
        if line.strip() == "<!-- toc -->":
            title = doc.add_paragraph()
            title.add_run("Contents").bold = True
            title.runs[0].font.size = Pt(14)
            _add_field(
                doc.add_paragraph(),
                'TOC \\o "1-1" \\h \\z \\u',
                "Contents: update the field in Word (right-click, Update field).",
            )
            i += 1
            continue
        if line.startswith("<!--"):
            i += 1
            continue
        if line.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.fullmatch(r"\|(-+\|)+", lines[i].strip()):
                    block.append(_split_row(lines[i]))
                i += 1
            _add_table(doc, block)
            continue
        image = re.fullmatch(r"!\[[^\]]*\]\(([^)]+)\)", line.strip())
        if image:
            path = (md_path.parent / image.group(1)).resolve()
            doc.add_picture(str(path), width=_picture_width(path))
            picture = doc.paragraphs[-1]
            picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
            picture.paragraph_format.keep_with_next = True  # caption stays on the same page
            i += 1
            continue
        heading = re.match(r"(#{1,3}) (.*)", line)
        if heading:
            level = len(heading.group(1))
            doc.add_heading(typography(heading.group(2)), level=0 if level == 1 else level - 1)
            i += 1
            continue
        if line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i][1:].strip())
                i += 1
            items = [b for b in block if b]
            for n, text in enumerate(items):
                bullet = text.startswith("- ")
                para = doc.add_paragraph(style="List Bullet" if bullet else None)
                _box_paragraph(para)  # first, so the later formatting lands in schema order
                _add_runs(para, text[2:] if bullet else text)
                para.paragraph_format.left_indent = Cm(1.2 if bullet else 0.5)
                para.paragraph_format.space_after = Pt(2)
                para.paragraph_format.keep_together = True
                if n < len(items) - 1:
                    para.paragraph_format.keep_with_next = True
                for run in para.runs:
                    run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue
        if line.startswith("- "):
            _add_runs(doc.add_paragraph(style="List Bullet"), line[2:])
            i += 1
            continue
        para = doc.add_paragraph()
        _add_runs(para, line)
        if line.startswith("**Figure") or line.startswith("**Table"):
            para.paragraph_format.keep_together = True
            if line.startswith("**Table"):
                para.paragraph_format.keep_with_next = True  # caption stays above its table
            for run in para.runs:
                run.font.size = Pt(9)
        i += 1

    doc.save(out_path)
    return out_path


if __name__ == "__main__":
    from src import config, package

    print(export())
    package.stamp(config.ROOT, "report/A3_report.docx")
