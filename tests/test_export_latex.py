"""The LaTeX export: conversion rules, the static checker, and a full build of the real report.

Why: no TeX compiler is available where the report is generated, so these tests (and
`check_tex`) are the only guard against a .tex that fails to compile or typesets wrongly.
"""

import re

import pytest

from src import config, report
from src import export_latex as xl

REPORT_TEXT = report.build()
TEX = xl.build_tex(REPORT_TEXT)


# ---------------------------------------------------------------- text conversion
def test_special_characters_are_escaped():
    out = xl.escape("a_b & 5% $x #y ~ ^ {z} \\")
    assert r"\&" in out and r"\%" in out and r"\$" in out and r"\#" in out
    assert r"\{z\}" in out and r"\textbackslash{}" in out and r"\_" in out


def test_symbols_units_and_negative_numbers():
    out = xl.plain("R² fell 0.72 -> 0.90 ± 0.1, ε = 0.1, gCO2/kWh, p < 0.001, -205 and 2000-02")
    assert "R$^2$" in out and r"$\rightarrow$" in out and r"$\pm$" in out
    assert r"$\varepsilon$" in out and "gCO$_2$/kWh" in out and "$<$ 0.001" in out
    assert "$-$205" in out and "2000-02" in out  # a hyphen inside a range stays a hyphen


def test_quotes_pair_up_but_apostrophes_stay():
    out = xl.plain("the world's 'weak' structure and \"if any\"")
    assert "world's" in out and "`weak'" in out and "``if any''" in out


def test_figure_table_section_appendix_and_citation_references():
    out = xl.plain(
        "Figure 3, Figures 4–6, Figure 2a, Figures 1, 3 and 9; Table 5; Section 6, Sections 2–4, "
        "§7.1–7.2 and §6; Appendix B [1] and [2, 3]"
    )
    assert r"Fig.~\ref{fig:3}" in out and r"Figs.~\ref{fig:4}--\ref{fig:6}" in out
    assert r"Fig.~\ref{fig:2}a" in out
    assert r"Figs.~\ref{fig:1}, \ref{fig:3} and \ref{fig:9}" in out
    assert r"Table~\ref{tab:5}" in out
    assert r"Section~\ref{sec:6}" in out and r"Sections~\ref{sec:2}--\ref{sec:4}" in out
    assert r"\S\ref{sec:7.1}--\ref{sec:7.2}" in out and r"\S\ref{sec:6}" in out
    assert r"Appendix~\ref{app:b}" in out
    assert r"~\cite{r1}" in out and r"~\cite{r2,r3}" in out


def test_a_figure_of_the_a1_report_is_not_turned_into_a_link():
    out = xl.plain("Figure 5: linear versus logarithmic axis, same series")
    assert "ref" not in out


def test_urls_and_dois_are_kept_whole():
    out = xl.plain("see https://otexts.com/fpp3/ and doi:10.1007/978-3-540-70956-5_7")
    assert r"\url{https://otexts.com/fpp3/}" in out
    assert r"doi:\url{10.1007/978-3-540-70956-5_7}" in out


def test_inline_markup_and_code_spans():
    out = xl.inline("**bold** and *italic* and `a_b/c.csv`")
    assert r"\textbf{bold}" in out and r"\emph{italic}" in out
    assert r"\texttt{a\_\allowbreak{}b/\allowbreak{}c.csv}" in out


def test_a_leading_bracket_is_guarded():
    assert xl.guard("[Statistics] x") == "{}[Statistics] x"
    assert xl.guard("plain") == "plain"


def test_todo_markers_are_red_so_they_cannot_be_missed():
    assert r"\textcolor{red}" in xl.plain("TODO(team) name")


# ---------------------------------------------------------------- blocks
def test_small_tables_are_one_column_and_wide_ones_span_both():
    small = xl.table_block([["Term", "Meaning"], ["a", "b"]], "Small.", 1)
    wide = xl.table_block([["A", "B", "C", "D"], ["x" * 30, "y" * 30, "z" * 30, "w"]], "Wide.", 2)
    assert small[0].startswith(r"\begin{table}") and r"\columnwidth" in "".join(small)
    assert wide[0].startswith(r"\begin{table*}") and r"\textwidth" in "".join(wide)
    assert r"\label{tab:2}" in wide


def test_a_table_always_gets_a_stretching_column():
    block = "".join(xl.table_block([["a", "b"], ["1", "2"]], "Short.", 3))
    assert "tabularx" in block and "Y" in re.search(r"\{(l|Y)+\}", block).group(0)


def test_every_figure_spans_both_columns_unless_listed_as_single_column(monkeypatch):
    """At one column the figures' text printed at about 3 pt, so all of them use full width."""
    assert xl.figure_block(2, "workflow.png", "c")[0].startswith(r"\begin{figure*}")
    assert r"width=\textwidth]{workflow.png}" in "".join(xl.figure_block(2, "workflow.png", "c"))
    assert TEX.count(r"\begin{figure*}") == len(report.FIGURE_ORDER)
    assert r"\begin{figure}" not in TEX
    monkeypatch.setattr(xl, "SINGLE_COLUMN_FIGURES", frozenset({"iter1_distributions.png"}))
    assert xl.figure_block(3, "iter1_distributions.png", "c")[0].startswith(r"\begin{figure}[")
    assert r"width=\columnwidth," in "".join(xl.figure_block(3, "iter1_distributions.png", "c"))


def test_tall_figures_are_capped_but_the_workflow_diagram_is_not():
    """The height cap keeps the PDF under 60 pages; the graded diagram keeps its full size."""
    assert "height=" + xl.MAX_HEIGHT in "".join(xl.figure_block(3, "iter1_distributions.png", "c"))
    assert "height=" not in "".join(xl.figure_block(2, "workflow.png", "c"))


def test_floats_may_use_float_pages_so_the_queue_cannot_overflow():
    assert xl.placement("figure*") == "[!tp]" and xl.placement("table*") == "[!tp]"
    assert xl.placement("figure") == "[!tbp]" and xl.placement("table") == "[!tbp]"
    assert "[!t]" not in TEX and TEX.count("[!tp]") > 20


def test_inference_box_becomes_a_shaded_block_with_bullets():
    box = "\n".join(
        xl.quote_block(
            ["> **I1-1.** **Claim.**", ">", "> - first", "> - second", ">", "> *Evidence:* a_b.png"]
        )
    )
    assert box.startswith(r"\begin{shaded}") and r"\end{shaded}" in box
    assert box.count(r"\item") == 2 and r"\emph{Evidence:}" in box


def test_abstract_is_one_plain_paragraph():
    text = xl.abstract_text(
        ["**Question.** Why?", "**Findings.**", "", "- One.", "- Two.", "**Limits.** None."]
    )
    assert text == "Why? One. Two. None."


# ---------------------------------------------------------------- the static checker
def test_check_tex_finds_each_kind_of_problem():
    bad = "\n\n".join(
        [
            r"\begin{figure}\label{a}\label{a}",
            r"\ref{missing} \cite{nokey} price $5 { \end{table}",
            "naïve ∞ **bold** [x] \\item [y]",
            r"\bibitem{unused} x",
        ]
    )
    problems = " | ".join(xl.check_tex(bad))
    for expected in (
        "unbalanced braces",
        "does not match",
        "label defined twice",
        "label that does not exist",
        "missing reference",
        "never cited",
        "cannot read",
        "odd number of $",
        "markdown or html left over",
        "optional argument",
    ):
        assert expected in problems, expected


# ---------------------------------------------------------------- the real report
def test_the_real_report_converts_without_problems():
    assert xl.check_tex(TEX) == []


def test_two_column_ieee_class_and_a4_are_used():
    assert r"\documentclass[conference,a4paper]{IEEEtran}" in TEX
    assert r"\begin{abstract}" in TEX and r"\begin{IEEEkeywords}" in TEX
    assert r"\begin{thebibliography}" in TEX and r"\appendices" in TEX


def test_authors_are_the_ones_on_the_a1_cover():
    names = [name for name, _, _ in config.TEAM]
    assert names == ["Ravi Abhinav", "N Munjikesh", "Rendla Venkata Pranav"]
    for name, roll, _ in config.TEAM:
        assert rf"\IEEEauthorblockN{{{name}}}" in TEX and roll in TEX
    assert TEX.count("Team Spectrum, IIIT Bangalore") == len(config.TEAM)


def test_every_figure_table_and_reference_of_the_report_is_in_the_tex():
    assert TEX.count(r"\includegraphics") == len(report.FIGURE_ORDER)
    assert len(re.findall(r"\\label\{tab:", TEX)) == len(report.TABLE_ORDER)
    assert len(re.findall(r"\\bibitem\{", TEX)) == len(report.REFERENCES)
    assert r"\includepdf[pages=-,fitpaper=true]{\AonePDF}" in TEX
    assert r"\IfFileExists{DAS732_A1_Report.pdf}" in TEX and "../../DAS732_A1_Report.pdf" in TEX


def test_pending_floats_are_flushed_before_the_a1_pages():
    """Compiling showed that without \\clearpage the last figures and tables came out after A1."""
    before = TEX.split(r"\includepdf")[0].rstrip().splitlines()
    assert r"\clearpage" in before[-3:]  # right before the A1 pages (a path definition may follow)


def test_images_are_found_in_the_zip_and_in_a_repository_clone():
    """A figure file name has no folder in it; \\graphicspath tries images/ (zip) and ../../images/
    (repository), so the .tex shows its pictures in both places."""
    assert r"\graphicspath{{images/}{../../images/}}" in TEX
    names = re.findall(r"\\includegraphics\[[^\]]*\]\{([^}]+)\}", TEX)
    assert len(names) == len(report.FIGURE_ORDER)
    for name in names:
        assert "/" not in name
        assert (config.ROOT / "images" / name).exists(), name


def test_figures_are_numbered_by_source_order_like_the_markdown():
    labels = [int(n) for n in re.findall(r"\\label\{fig:(\d+)\}", TEX)]
    assert labels == list(range(1, len(labels) + 1))


def test_no_number_is_lost_in_conversion():
    """Every number in the markdown body is still in the LaTeX body (only the format changes)."""
    number = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
    body_md = REPORT_TEXT.split("## 1. Introduction")[1].split("## 10. References")[0]
    body_tex = TEX.split(r"\section{Introduction and research question}")[1].split(
        r"\section*{Team and Contributions}"
    )[0]
    missing = [n for n in set(number.findall(body_md)) if n not in body_tex]
    # figure and table numbers become \ref labels, and "Table 1" style words are not numbers here
    assert [n for n in missing if len(n) > 2 or "." in n] == []


def test_export_writes_and_stages_a_self_contained_folder(tmp_path):
    md = tmp_path / "r.md"
    md.write_text(REPORT_TEXT, encoding="utf-8")
    tex = xl.export(md_path=md, tex_path=tmp_path / "out" / "A3_report.tex", stage=False)
    assert tex.read_text(encoding="utf-8") == TEX
    xl.stage_assets(tmp_path / "out")
    assert (tmp_path / "out" / "DAS732_A1_Report.pdf").exists()
    assert len(list((tmp_path / "out" / "images").glob("*.png"))) == len(report.FIGURE_ORDER)


def test_export_refuses_output_with_problems(tmp_path):
    md = tmp_path / "r.md"
    md.write_text(
        REPORT_TEXT.replace("[2]", "[99]", 1), encoding="utf-8"
    )  # a citation with no entry
    with pytest.raises(ValueError, match="problems"):
        xl.export(md_path=md, tex_path=tmp_path / "A3_report.tex", stage=False)
