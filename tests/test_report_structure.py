"""Guards for the report layout (A3_PLAN report blueprint): order, references, wording.

Why: the report is generated, so a structural mistake (a figure out of order, a reference that
is listed but never cited, an inference whose number changed during layout) would repeat on
every rebuild. These tests catch each of them once, on the real results.
"""

import re

import pandas as pd
import pytest

from src import export_docx, report

REPORT_TEXT = report.build()


def _registry(names):
    return pd.DataFrame(
        {
            "filename": names,
            "what_it_shows": "shows",
            "why_this_chart": "why",
            "inference_id": ["I1-1"] + [None] * (len(names) - 1),
        }
    )


# ---------------------------------------------------------------- figure counter
def test_figure_numbers_are_known_before_placement():
    fig = report.FigureCounter(
        _registry(["a.png", "b.png", "c.png"]), order=["a.png", "b.png", "c.png"]
    )
    assert fig.ref("c.png") == "Figure 3"
    assert fig.span("a.png", "b.png", "c.png") == "Figures 1–3"
    assert fig.span("a.png", "c.png") == "Figures 1 and 3"


def test_a_figure_placed_out_of_order_or_twice_is_an_error():
    order = ["a.png", "b.png"]
    fig = report.FigureCounter(_registry(order), order=order)
    with pytest.raises(ValueError, match="out of order"):
        fig.place("b.png")
    fig.place("a.png")
    with pytest.raises(ValueError, match="twice"):
        fig.place("a.png")
    with pytest.raises(KeyError):
        fig.place("z.png")


def test_ranges_join_consecutive_numbers():
    assert report._ranges([3, 4, 5, 6, 17]) == "3–6, 17"
    assert report._ranges([]) == ""


# ---------------------------------------------------------------- the generated report
def test_every_registered_figure_is_placed_in_the_planned_order():
    assert "figures registered but not placed" not in REPORT_TEXT
    placed = re.findall(r"!\[Figure \d+\]\(\.\./images/([^)]+)\)", REPORT_TEXT)
    assert placed == report.FIGURE_ORDER


def test_every_figure_is_mentioned_in_the_text_before_it_appears():
    lines = REPORT_TEXT.splitlines()
    for number, line in enumerate(lines):
        image = re.match(r"!\[Figure (\d+)\]", line)
        if not image:
            continue
        n = int(image.group(1))
        before = "\n".join(lines[:number])
        mentioned = set()
        for m in re.finditer(r"Figures? (\d+)(?:–(\d+)|((?:, \d+)*) and (\d+))?", before):
            first = int(m.group(1))
            if m.group(2):
                mentioned.update(range(first, int(m.group(2)) + 1))
            else:
                mentioned.add(first)
                mentioned.update(int(x) for x in re.findall(r"\d+", m.group(3) or ""))
                if m.group(4):
                    mentioned.add(int(m.group(4)))
        assert n in mentioned, f"Figure {n} is never mentioned before it is shown"


def test_tables_are_numbered_without_gaps():
    numbers = [int(n) for n in re.findall(r"^\*\*Table (\d+)\.", REPORT_TEXT, re.M)]
    assert numbers == list(range(1, len(numbers) + 1))
    assert len(numbers) == len(report.TABLE_ORDER)


def test_every_reference_is_cited_and_every_citation_is_listed():
    body, tail = REPORT_TEXT.split("## 10. References")
    listing = tail.split("## Team and contributions")[0]
    listed = {int(n) for n in re.findall(r"^\[(\d+)\]", listing, re.M)}
    cited = {
        int(x) for group in re.findall(r"\[(\d+(?:, \d+)*)\]", body) for x in group.split(", ")
    }
    assert listed == cited and listed


def test_references_are_numbered_in_order_of_first_citation():
    body = REPORT_TEXT.split("## 10. References")[0]
    first_seen = []
    for group in re.findall(r"\[(\d+(?:, \d+)*)\]", body):
        for n in (int(x) for x in group.split(", ")):
            if n not in first_seen:
                first_seen.append(n)
    assert first_seen == sorted(first_seen)


def test_citations_object_rejects_unknown_keys_and_reuses_numbers():
    cite = report.Citations()
    assert cite("keim") == "[1]"
    assert cite("holm", "keim") == "[1, 2]"
    with pytest.raises(KeyError):
        cite("nobody")


def test_executive_summary_is_short():
    summary = REPORT_TEXT.split("## Executive summary")[1].split("## 1. Introduction")[0]
    assert len(summary.split()) <= 220


def test_sections_come_in_the_planned_order():
    headings = re.findall(r"^## (.*)$", REPORT_TEXT, re.M)
    wanted = [
        "Executive summary",
        "1. Introduction",
        "2. Dataset",
        "3. The visual analytics workflow",
        "4. Data handling",
        "5. Iteration 1",
        "6. The feedback loop",
        "7. Iteration 2",
        "8. Discussion",
        "9. Conclusion",
        "10. References",
        "Team and contributions",
        "Appendix A",
        "Appendix B",
    ]
    assert len(headings) == len(wanted)
    for got, expected in zip(headings, wanted, strict=True):
        assert got.startswith(expected), (got, expected)


def test_all_ten_inferences_appear_with_a_row_in_the_register():
    ids = ("I1-1", "I1-2", "I1-3", "I1-4", "I2-1", "I2-2", "I2-3", "I2-4", "I2-5", "I2-6")
    for inference_id in ids:
        assert f"> **{inference_id}.**" in REPORT_TEXT
        assert re.search(rf"^\| {inference_id} \|", REPORT_TEXT, re.M)


# ---------------------------------------------------------------- inference boxes
def test_sentence_split_keeps_e_g_and_decimals_together():
    text = (
        "Group A (n = 45, e.g. India, Brazil) rose 3.5 pp. Group B fell. "
        "Then (see Table 3) it ended."
    )
    assert report.sentences(text) == [
        "Group A (n = 45, e.g. India, Brazil) rose 3.5 pp.",
        "Group B fell.",
        "Then (see Table 3) it ended.",
    ]


def test_a_very_long_claim_is_cut_at_its_first_colon_and_split_by_item():
    items = "; ".join(f"A{i} name (n = {i}, e.g. X, Y)" for i in range(1, 6))
    claim_text = "K-means gives 5 groups: " + items + " " + "word " * 40 + "end."
    claim, bullets = report.claim_and_bullets(claim_text + " Next sentence.")
    assert claim == "K-means gives 5 groups."
    assert bullets[-1] == "Next sentence."
    assert len(bullets) >= 5


def test_semicolons_inside_brackets_do_not_split_a_sentence():
    """A country list inside parentheses (I1-2) stays one sentence; a list of items is split."""
    inside = "The cluster (C8, n = 8: Cook Islands; Honduras; Namibia; Yemen) is small " + "x " * 45
    claim, bullets = report.claim_and_bullets("Claim here. " + inside.strip() + ".")
    assert claim == "Claim here." and len(bullets) == 1
    assert "Cook Islands; Honduras; Namibia; Yemen" in bullets[0]


def test_layout_never_changes_a_number_in_an_inference():
    """Splitting an inference into claim and bullets must keep every number."""
    import json

    from src import config

    inferences = json.loads(config.INFERENCES_JSON.read_text(encoding="utf-8"))
    number = re.compile(r"[-+]?\d[\d,]*\.?\d*")
    for inference_id, entry in inferences.items():
        claim, bullets = report.claim_and_bullets(entry["statement"])
        shown = number.findall(" ".join([claim] + bullets))
        assert shown == number.findall(entry["statement"]), inference_id


# ---------------------------------------------------------------- the docx
def test_exported_docx_has_proper_symbols_and_no_placeholders_in_the_text_layer(tmp_path):
    import docx

    from src import config

    # export the text built above, not whatever markdown is on disk; images get absolute paths
    images = (config.ROOT / "images").as_posix()
    md = tmp_path / "r.md"
    md.write_text(REPORT_TEXT.replace("](../images/", f"]({images}/"), encoding="utf-8")
    out = export_docx.export(md_path=md, out_path=tmp_path / "r.docx")
    document = docx.Document(out)
    text = "\n".join(p.text for p in document.paragraphs)
    text += "\n".join(c.text for t in document.tables for r in t.rows for c in r.cells)
    for ascii_stand_in in ("->", "+/-", ">=", "<="):
        assert ascii_stand_in not in text
    assert len(document.inline_shapes) == len(report.FIGURE_ORDER)


def test_typography_maps_ascii_stand_ins():
    assert export_docx.typography("0.72 -> 0.90, +4.4 +- 7.3, Holm p >= 1, rho = 0.9") == (
        "0.72 → 0.90, +4.4 ± 7.3, Holm p ≥ 1, ρ = 0.9"
    )


# ---------------------------------------------------------------- team and AI disclosure
def test_figure_index_and_glossary_tables_are_gone():
    assert "Figure index" not in REPORT_TEXT and "Glossary" not in REPORT_TEXT
    assert "File in images/" not in REPORT_TEXT
    assert "images" not in report.TABLE_ORDER and "glossary" not in report.TABLE_ORDER
    assert not hasattr(report, "GLOSSARY")


def test_the_report_names_team_spectrum_and_each_members_contribution():
    from src import config

    assert "Team Spectrum" in REPORT_TEXT.split("## Executive summary")[0]
    section = REPORT_TEXT.split("## Team and contributions")[1].split("## Appendix A")[0]
    for (name, roll, _), detail in zip(config.TEAM, config.CONTRIBUTIONS, strict=True):
        assert f"**{name} ({roll}).** {detail}" in section


def test_every_member_has_an_ai_disclosure_form_in_the_course_layout():
    from src import config

    appendix = REPORT_TEXT.split("## Appendix A.")[1].split("## Appendix B.")[0]
    assert appendix.count("### AI disclosure statement:") == len(config.TEAM) == 3
    sections = (
        "1. Data Processing and Python Code Generation",
        "2. Interactive Web Dashboards (JavaScript)",
        "3. Visual Analytics Intelligence Tooling (Tableau)",
        "4. Report Writing, Data Analysis, and Documentation",
        "5. Integrity and Originality Validation",
    )
    for name, roll, _ in config.TEAM:
        form = appendix.split(f"### AI disclosure statement: {name}")[1].split("### AI disclosure")[
            0
        ]
        assert f"**Name of Student:** {name}" in form and f"**Roll Number:** {roll}" in form
        for heading in sections:
            assert f"**{heading}**" in form, (name, heading)
        assert "Claude Code" in form


def test_each_student_has_their_own_statement_and_tools_not_the_standard_certification():
    """Section 5 holds each member's own statement; the form's stock certification is not used."""
    from src import config

    appendix = REPORT_TEXT.split("## Appendix A.")[1].split("## Appendix B.")[0]
    assert "I certify" not in appendix and "TODO(team)" not in appendix
    for (name, _, _), ai_use in zip(config.TEAM, config.AI_USE, strict=True):
        form = appendix.split(f"### AI disclosure statement: {name}")[1].split("### AI disclosure")[
            0
        ]
        assert f"**Core Logic & Analysis Statement:** {ai_use['statement']}" in form, name
        assert ai_use["learning"] in form and ai_use["code"] in form, name
        assert f"**Link to Chat Transcripts (If applicable):** {config.AI_TRANSCRIPTS}." in form


def test_checkboxes_are_ticked_only_for_what_the_project_record_shows():
    from src import report as r

    assert r._checks([(True, "a"), (False, "b")]) == "- [x] a\n- [ ] b\n"
