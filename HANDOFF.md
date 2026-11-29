# Hand-off: what the team still has to do

**Deadline: Sun Nov 29, 2026, 11:59 pm IST (hard, no late submissions).** Submit as early as you
can. **Every member must attend the viva (week of Nov 30); anyone absent gets 0 for A3.**

The analysis, notebook, tests and audits are finished. The report exists in two forms, both
generated from `results/` by the same code: a **two-column IEEE-style LaTeX report** (the one to
submit; already compiled to PDF) and a Word copy. What is left is the references check, the
AI note, the video and the submission itself.

## 0. Check the repo is green (2 min)

```bash
pytest -q && ruff check src tests && python -m src.number_audit && python -m src.figure_audit
```

All four must pass. `python -m src.package` lists exactly what is still missing.

## 1. The IEEE report is compiled: `report/A3_report.pdf` (Nov 29)

`report/A3_report.pdf` (9.9 MB, 59 pages) was compiled from `report/latex/A3_report.tex` with
Tectonic 0.17.0 (an XeTeX-based engine). It has the 26-page A3 report (its last page is the
"Appendix B · A1 report" divider) followed by the 33-page A1 report, appended by the `.tex` itself
with pdfpages: no manual merge. Every figure spans both columns, tall figures are capped at 40% of
the text height (the workflow diagram is not), and six figures that repeat a table or another
figure are kept in `images/` but not printed (`APPENDIX_ONLY_FIGURES` in `src/report.py`; Appendix
A says so). The figure-index and glossary tables were removed. That keeps the PDF under 60 pages,
**with one page to spare**. I rendered pages to images and looked at them: two columns, three
authors (each with "Team Spectrum"), abstract, shaded inference boxes, 26 figures and 13 tables
inside the A3 part, no `??` references, no LaTeX errors.

Compiling it found two real bugs, both fixed in `src/export_latex.py`: floats still waiting for a
page were printed *after* the A1 pages (a `\clearpage` was missing before `\includepdf`), and two
figures vanished. Static checks alone had missed both.

**Not tested:** pdfLaTeX (the Overleaf default). The `.tex` uses only standard packages and
should compile there, but the PDF in the repo comes from Tectonic. If Overleaf gives an error,
send me the first line of the log starting with `!`.

**The PDF must be rebuilt after every change.** The packager knows what each generated file was
built from: `report/build_stamps.json` records a fingerprint of `results/` for every deliverable
and, for the PDF, of the `.tex` it was compiled from. It flags a file built from other results or
another `.tex` (file times no longer matter, so a fresh clone is not flagged). The generators stamp
their own output; the PDF needs one extra command after compiling:

```bash
python -m src.report && python -m src.export_latex       # rebuilds and stamps the .tex
tectonic report/latex/A3_report.tex --outdir report      # or: cd report/latex && pdflatex A3_report.tex (twice)
python -m src.package --stamp report/A3_report.pdf       # records which .tex the PDF came from
```

Tectonic is one binary (https://github.com/tectonic-typesetting/tectonic/releases); it downloads
the TeX packages it needs on first use. Or use Overleaf: upload `report/A3_report_overleaf.zip`
(`.tex` + 32 images + the A1 PDF; upload the zip, not the `.tex` alone, or the images are missing),
compile with pdfLaTeX, and save the result as `report/A3_report.pdf`.

**Compiling from a clone of the repository also works**: the `.tex` looks for the images in
`../../images/` and for the A1 PDF in `../../DAS732_A1_Report.pdf` when no copy sits next to it.

What to look at in the PDF before submitting:
- float pages: the report has 39 two-column floats (26 figures and 11 of the 13 tables), so some
  pages hold only figures; page 21 holds the last figure (Fig. 26, the forecast);
- the three AI disclosure forms (Appendix A, pages 23-25) are set in small type; the typewriter text
  in the reproducibility paragraph is stretched by justification;
- adding text (for example the students' own certifications) can push the PDF to 60 pages, which
  is over the limit: it has one page to spare, so keep those answers short;
- the Word copy (`report/A3_report.docx`) and the old deck (`video/A3_slides.pptx`) still embed
  figures from before the Nov 29 figure pass: the packager reports them as unstamped until they
  are rebuilt. The three speaker decks were rebuilt after it (5-minute version, new figures);
  they have no generator in the repo;
- the six red **TODO(team)** markers (see section 2) must be gone: they are the certification and
  transcript-link lines of the three AI disclosure forms.

## 2. Placeholders to fill (10 min), then rebuild

- **Authors** are already in `TEAM` in `src/config.py` (Ravi Abhinav BT2024239, N Munjikesh
  BT2024247, Rendla Venkata Pranav BT2024221, in the order of the A1 cover). If the A3 team
  differs from A1, change `TEAM`. The roles (A, B, C) and `CONTRIBUTIONS` there follow the team
  split of `A3_PLAN.md` section 9; check that each member's description is right. The team name is
  `TEAM_NAME` ("Spectrum").
- **AI disclosure forms (Appendix A):** `_disclosure_form` in `src/report.py` builds one form per
  member in the course's layout. The tool, the ticked boxes and the descriptions come from the
  project record (the AI agent wrote the code and drafted the text); check each one is true for
  that student. **Each student must write section 5 themselves**: the "Core Logic & Analysis
  Statement" and the transcript link are `TODO(team)`. The form's standard certification
  ("my own critical thinking... AI only for debugging, boilerplate and copyediting") was not filled
  in for them, because it does not match what section 1 and 4 say. Edit the two lines in
  `_disclosure_form`, rebuild, and check the PDF is still under 60 pages.
- **Slide 17 and `README.md`** still say `TODO(team)`: one line per member (name, roll number,
  modules owned, part spoken in the video). The slide text is in `src/slides.py`.
- `video/script.md` uses speakers A, B and C; replace them with names. Every member speaks.
- Then rebuild: `python -m src.report && python -m src.export_latex && python -m src.slides`
  (add `&& python -m src.export_docx` if you also want the Word copy).

**Freeze rule:** the `.tex` is generated. Do not edit it by hand and then rebuild: the rebuild
overwrites it. Change content in `src/report.py` and layout in `src/export_latex.py`; if you
must hand-edit the `.tex` at the last minute, never run `export_latex` again afterwards.

## 3. References and facts (≈30 min)

**Check the 23 references against their sources** (year, journal, volume, pages). The agent wrote
the ones that were not in the old draft from memory: Breusch & Pagan 1979; MacKinnon & White
1985; Kruskal & Wallis 1952; Mann & Whitney 1947; Lloyd 1982; Dempster, Laird & Rubin 1977;
Rousseeuw 1987; Hubert & Arabie 1985; Holt 2004; Hyndman & Athanasopoulos 2021. Also confirm the
A1 facts quoted in sections I and IV (`A1_*` in `src/config.py`) and the A1 section and figure
names in the first table (only the section names and the title of A1 Figure 5 were confirmed).
Then check the report against `CLAUDE.md` section 5 (STEPS 179); `results/submission_checklist.md`
records what is verified.

## 4. Video (6–8 min) (≈1.5 h)

- Record following `video/script.md`, with `video/A3_slides.pptx` on screen. The numbers are
  on the slides: read them, do not improvise new ones.
- Demo cells for the viva are listed at the bottom of the script (leakage guard, pre-2019
  guard, `pytest -q`).
- Save the recording in `video/` (`.mp4`); `src/package.py` looks for it there.

## 5. Package and submit

```bash
python -m src.package     # must exit 0; builds submission/ and submission.zip
```

It also fails while `TODO(team)` is still in the `.tex`, the Word copy, the README or the slides,
or while `report/A3_report.pdf` is missing. Submit before the deadline, and keep the zip.

## 6. Viva prep: what to be ready to explain

`report/viva_qa.md` has the questions. Besides those, these decisions are documented but
easy to be caught out on:
- **RF v2 has 162 countries, RF v1 has 165.** Both are scored on the same 162 so the
  comparison is fair (`results/rf_comparison.csv`).
- **Archetypes are clustered on path features and the CLR mix only**, not on income level or
  producer history, "so the archetypes describe change, not size" (`config.py`). The plan's
  §6.3 example names ("Fossil producers", "Low-energy developing") would need those features,
  so the rule-based names differ from the plan's examples. This was a deliberate choice.
- **The archetypes are weakly separated** (silhouette below the iteration 1 clusters) but
  stable across seeds. The report says so. Do not call them "natural types".
- **Qatar's GDP growth looks implausible** in this dataset; it cannot be checked without
  external data, so it is never used as an example.
- **Five folds are too few** to test RF v1 against v2 formally; the report calls the
  comparison descriptive.
- **Producers are not significantly dirtier** (contradicts the plan's expectation) and
  **trend methods do not all beat the naive forecast**: both are in the table of rejected plan
  hypotheses (`results/iter1_hypothesis_check.csv`, `results/iter2_hypothesis_check.csv`).
- **"Significant" is used in two senses.** The brief says the feedback loop needs a
  "significant transformation"; the report calls that *substantial* and keeps "statistically
  significant" for tests with a p-value.

## Not done by the agent (needs a person)

Each student's own AI-disclosure certification (section 5 of their form), the references check, names in the slides and README, the video, trying the
`.tex` on Overleaf (pdfLaTeX) if you want to submit from there, and the submission itself. The
regenerated Word copy (`report/A3_report.docx`) and slides (`video/A3_slides.pptx`) are in the
working tree and are not committed: review `git status` and commit when you are satisfied.
