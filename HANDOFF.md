# Hand-off: what the team still has to do

**Deadline: Sun Nov 29, 2026, 11:59 pm IST (hard, no late submissions).** Submit as early as you
can. **Every member must attend the viva (week of Nov 30); anyone absent gets 0 for A3.**

The analysis, notebook, tests and audits are finished. The report exists in two forms, both
generated from `results/` by the same code: a **two-column IEEE-style LaTeX report** (the one to
submit) and a Word copy. What is left is compiling the LaTeX once, the references check, the AI
note, the video and the submission itself.

## 0. Check the repo is green (2 min)

```bash
pytest -q && ruff check src tests && python -m src.number_audit && python -m src.figure_audit
```

All four must pass. `python -m src.package` lists exactly what is still missing.

## 1. Compile the IEEE report (10 min) — nobody has compiled it yet

The agent had no TeX compiler, so `report/latex/A3_report.tex` is **checked statically only**
(braces, environments, labels, citations, characters; `tests/test_export_latex.py`) and has
never been through pdfLaTeX. Do this first, so any compile error is found early.

**Overleaf (easiest; IEEEtran and pdfpages are built in):** New Project → Upload Project →
`report/A3_report_overleaf.zip`. Main file `A3_report.tex`, compiler pdfLaTeX. It compiles twice
automatically. Download the PDF.

**Local TeX Live / MiKTeX:**

```bash
python -m src.report && python -m src.export_latex     # rebuilds report/latex/ and the zip
cd report/latex && pdflatex A3_report.tex && pdflatex A3_report.tex
```

Save the result as `report/A3_report.pdf` (the packager looks for that path). **The A1 report
is appended by the `.tex` itself** (pdfpages, Appendix B, last pages): no manual merge.

If it does not compile, send me the first error in the log (the line starting with `!`).

What to look at in the PDF:
- the title block shows the three authors (copied from the A1 cover page) and two columns;
- the abstract, index terms and roman-numbered sections are there;
- figures: 21 span both columns, 11 sit in one column; check none is illegible, and that no
  float page is mostly empty (the report has 34 two-column floats, so a few float pages are
  expected);
- every `Fig.`/`Table`/section cross-reference shows a number, never `??` (if one does, run
  pdfLaTeX a second time);
- the red **TODO(team)** markers (see section 2) are gone before you submit;
- page count: a rough area estimate gives about 22–28 pages for the A3 part (not measured; 32
  figures at two-column width take about 13 pages' worth of space). The A1 report adds its own
  33 pages at the end.

## 2. Placeholders to fill (10 min), then rebuild

- **Authors** are already in `TEAM` in `src/config.py` (Ravi Abhinav BT2024239, N Munjikesh
  BT2024247, Rendla Venkata Pranav BT2024221, in the order of the A1 cover). If the A3 team
  differs from A1, change `TEAM`. The "modules led" column is `TODO(team)`: it shows in the Word
  copy only; the IEEE author block does not use it.
- **AI-usage note:** replace the `TODO(team)` text at the end of `src/report.py` (search for
  `AI usage and contributions`): say what each member reviewed and verified, and link the signed
  per-member declarations if the course requires them (A1 had them; the A3 brief does not
  mention them, so check with the instructor).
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

Compiling the LaTeX (never done), the AI-usage note, the references check, names in the slides and
README, the video, the PDF export and the submission itself. Today's changes (report generator,
both exporters, tests, docs, regenerated report and slides) are in the working tree and are not
committed: review `git status` and commit when you are satisfied.
