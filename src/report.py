"""Build report/A3_report.md from results/ (every number is read, never typed).

Why generated: the report quotes about a hundred numbers. Reading each one from the
results files means a re-run of the notebook can never leave the report out of date, and
the viva answer to "where does this number come from?" is always a file name.

Figures and tables are numbered from two ordered lists (FIGURE_ORDER, TABLE_ORDER), so the
text can point forward ("Figure 9 shows ...") and a figure placed out of order is an error.
Captions and the "why this chart" sentence come from results/figures.csv, which
plots.save_figure() fills when the figure is made. Inference text comes from
results/inferences.json. References are numbered in order of first citation, and only the
ones the text cites are listed.
"""

import datetime
import json
import re
from pathlib import Path

import pandas as pd

from src import config, knowledge, logbook

REPORT_DIR = config.ROOT / "report"
REPORT_MD = REPORT_DIR / "A3_report.md"
IMAGE_PREFIX = "../images/"

# Figures in the order they appear. Numbers come from this list.
# Six figures stay in images/ but not in the report body, to keep the PDF under 60 pages: each
# repeats a table or another figure (correlations, both importance bars, the iteration 1 k scan,
# the loop table, the silhouette bars). They are still in images/; Appendix A says so.
APPENDIX_ONLY_FIGURES = [
    "iter1_corr_pearson_vs_spearman.png",
    "iter1_kmeans_k_selection.png",
    "iter1_rf_importance.png",
    "loop_before_after_table.png",
    "iter2_vs_iter1_silhouette.png",
    "iter2_rf_importance.png",
]
FIGURE_ORDER = [
    "iter1_missingness_heatmap.png",
    "workflow.png",
    "iter1_distributions.png",
    "iter1_gdp_vs_energy_linear.png",
    "iter1_ols_residuals.png",
    "iter1_global_mix_area.png",
    "iter1_lowcarbon_choropleth_2018.png",
    "iter1_change_2000_2018.png",
    "iter1_kmeans_pca.png",
    "iter1_kmeans_map.png",
    "iter1_rf_pred_vs_actual.png",
    "iter1_rf_residual_map.png",
    "loop_skew_before_after.png",
    "loop_clr_before_after.png",
    "iter2_decoupling_quadrant.png",
    "iter2_decoupling_by_tier.png",
    "iter2_slope_lowcarbon_by_income.png",
    "iter2_loglog_gdp_energy.png",
    "iter2_k_selection.png",
    "iter2_archetype_profiles.png",
    "iter2_archetype_map.png",
    "iter2_archetype_small_multiples.png",
    "iter2_producers_carbon.png",
    "iter2_rf_improvement.png",
    "iter2_shap_summary.png",
    "iter2_forecast_vs_actual.png",
]

# Tables in the order they appear (caption above the table).
TABLE_ORDER = [
    "a1",
    "families",
    "tiers",
    "modules",
    "method_chart",
    "funnel",
    "loop",
    "skew",
    "archetypes",
    "forecast",
    "register",
    "unsupported",
    "compare",
]

# Every reference the report can cite. Only the cited ones are printed, numbered by first use.
REFERENCES = {
    "a1": "DAS732 A1 report, Team Spectrum (2026). *The World Energy Transition, 1990–2022* "
    "(Appendix B).",
    "keim": "D. Keim, G. Andrienko, J.-D. Fekete, C. Görg, J. Kohlhammer and G. Melançon (2008). "
    "Visual Analytics: Definition, Process, and Challenges. In *Information Visualization: "
    "Human-Centered Issues and Perspectives*, LNCS 4950, Springer, pp. 154–175. "
    "doi:10.1007/978-3-540-70956-5_7",
    "owid": "Our World in Data. World Energy Consumption dataset (energy-data). "
    "https://github.com/owid/energy-data, distributed via Kaggle: "
    "https://www.kaggle.com/datasets/pralabhpoudel/world-energy-consumption",
    "sklearn": "F. Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of "
    "Machine Learning Research* 12: 2825–2830.",
    "statsmodels": "S. Seabold and J. Perktold (2010). statsmodels: Econometric and statistical "
    "modeling with Python. *Proceedings of the 9th Python in Science Conference*.",
    "mann": "H. B. Mann (1945). Nonparametric tests against trend. *Econometrica* 13(3): 245–259.",
    "hamed": "K. H. Hamed and A. R. Rao (1998). A modified Mann-Kendall trend test for "
    "autocorrelated data. *Journal of Hydrology* 204(1–4): 182–196.",
    "sen": "P. K. Sen (1968). Estimates of the regression coefficient based on Kendall's tau. "
    "*Journal of the American Statistical Association* 63(324): 1379–1389.",
    "bp": "T. S. Breusch and A. R. Pagan (1979). A simple test for heteroscedasticity and random "
    "coefficient variation. *Econometrica* 47(5): 1287–1294.",
    "hc3": "J. G. MacKinnon and H. White (1985). Some heteroskedasticity-consistent covariance "
    "matrix estimators with improved finite sample properties. *Journal of Econometrics* "
    "29(3): 305–325.",
    "kw": "W. H. Kruskal and W. A. Wallis (1952). Use of ranks in one-criterion variance "
    "analysis. *Journal of the American Statistical Association* 47(260): 583–621.",
    "holm": "S. Holm (1979). A simple sequentially rejective multiple test procedure. "
    "*Scandinavian Journal of Statistics* 6(2): 65–70.",
    "mw": "H. B. Mann and D. R. Whitney (1947). On a test of whether one of two random "
    "variables is stochastically larger than the other. *Annals of Mathematical Statistics* "
    "18(1): 50–60.",
    "aitchison": "J. Aitchison (1986). *The Statistical Analysis of Compositional Data*. "
    "Chapman and Hall, London.",
    "lloyd": "S. P. Lloyd (1982). Least squares quantization in PCM. *IEEE Transactions on "
    "Information Theory* 28(2): 129–137.",
    "em": "A. P. Dempster, N. M. Laird and D. B. Rubin (1977). Maximum likelihood from "
    "incomplete data via the EM algorithm. *Journal of the Royal Statistical Society B* "
    "39(1): 1–38.",
    "silhouette": "P. J. Rousseeuw (1987). Silhouettes: a graphical aid to the interpretation and "
    "validation of cluster analysis. *Journal of Computational and Applied Mathematics* "
    "20: 53–65.",
    "kaufman": "L. Kaufman and P. J. Rousseeuw (1990). *Finding Groups in Data: An Introduction "
    "to Cluster Analysis*. Wiley, New York.",
    "ari": "L. Hubert and P. Arabie (1985). Comparing partitions. *Journal of Classification* "
    "2(1): 193–218.",
    "breiman": "L. Breiman (2001). Random Forests. *Machine Learning* 45(1): 5–32.",
    "shap": "S. M. Lundberg and S.-I. Lee (2017). A Unified Approach to Interpreting Model "
    "Predictions. *Advances in Neural Information Processing Systems* 30 (NeurIPS 2017).",
    "holt": "C. C. Holt (2004). Forecasting seasonals and trends by exponentially weighted "
    "moving averages. *International Journal of Forecasting* 20(1): 5–10.",
    "fpp3": "R. J. Hyndman and G. Athanasopoulos (2021). *Forecasting: Principles and Practice*, "
    "3rd edition. OTexts, Melbourne. https://otexts.com/fpp3/",
}

# Why each Statistics / Unsupervised / Supervised label, shown in the inference register
INFERENCE_TYPES = {
    "I1-1": "Statistics",
    "I1-2": "Unsupervised",
    "I1-3": "Statistics",
    "I1-4": "Supervised",
    "I2-1": "Statistics",
    "I2-2": "Statistics",
    "I2-3": "Unsupervised",
    "I2-4": "Statistics",
    "I2-5": "Supervised",
    "I2-6": "Supervised",
}

FORECAST_LABELS = {
    "holt": "linear Holt",
    "holt_damped": "damped Holt",
    "arima_110": "ARIMA(1,1,0)",
}

FAMILY_ORDER = [
    "Identity and economy",
    "Primary energy",
    "Electricity generated",
    "Electricity mix (% of generation)",
    "Emissions and carbon intensity",
    "Fossil production per person (to 2016)",
]


class Citations:
    """Numbers references by first use; `listing()` prints only the cited ones."""

    def __init__(self) -> None:
        self.order: list[str] = []

    def __call__(self, *keys: str) -> str:
        nums = []
        for key in keys:
            if key not in REFERENCES:
                raise KeyError(f"unknown reference {key!r}")
            if key not in self.order:
                self.order.append(key)
            nums.append(self.order.index(key) + 1)
        return "[" + ", ".join(str(n) for n in sorted(nums)) + "]"

    def listing(self) -> str:
        return "\n".join(f"[{i}] {REFERENCES[k]}" for i, k in enumerate(self.order, start=1))


class FigureCounter:
    """Numbers figures from FIGURE_ORDER and renders their markdown block."""

    def __init__(self, registry: pd.DataFrame, order: list[str] = FIGURE_ORDER):
        self.registry = registry.set_index("filename")
        self.order = [f for f in order if f in self.registry.index]
        self.numbers = {f: i + 1 for i, f in enumerate(self.order)}
        self.placed: list[str] = []

    def ref(self, filename: str) -> str:
        """'Figure n', usable before the figure is placed."""
        return f"Figure {self.numbers[filename]}"

    def span(self, *filenames: str) -> str:
        """'Figures 3–6' for consecutive figures, 'Figures 3, 5 and 9' otherwise."""
        nums = sorted(self.numbers[f] for f in filenames)
        if len(nums) == 1:
            return f"Figure {nums[0]}"
        if nums == list(range(nums[0], nums[-1] + 1)):
            return f"Figures {nums[0]}–{nums[-1]}"
        return "Figures " + ", ".join(str(n) for n in nums[:-1]) + f" and {nums[-1]}"

    def place(self, filename: str) -> str:
        if filename not in self.numbers:
            raise KeyError(f"{filename} is not registered in figures.csv or FIGURE_ORDER")
        if filename in self.placed:
            raise ValueError(f"{filename} placed twice")
        expected = self.order[len(self.placed)]
        if filename != expected:
            raise ValueError(f"{filename} placed out of order: {expected} comes next")
        self.placed.append(filename)
        n = self.numbers[filename]
        row = self.registry.loc[filename]
        return (
            f"![Figure {n}]({IMAGE_PREFIX}{filename})\n\n"
            f"**Figure {n}.** {row['what_it_shows']} "
            f"*Why this chart:* {row['why_this_chart']}\n"
        )

    def numbers_for_inference(self, inference_id: str) -> list[int]:
        """Numbers of the placed figures that the registry links to one inference."""
        linked = self.registry[self.registry["inference_id"] == inference_id].index
        return sorted(self.numbers[f] for f in linked if f in self.numbers)


def _ranges(nums: list[int]) -> str:
    """[3, 4, 5, 6, 17] -> '3–6, 17'."""
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f"{nums[i]}–{nums[j]}")
        i = j + 1
    return ", ".join(out)


def _tn(key: str) -> int:
    return TABLE_ORDER.index(key) + 1


def _tref(key: str) -> str:
    return f"Table {_tn(key)}"


def _tcap(key: str, text: str) -> str:
    return f"**Table {_tn(key)}.** {text}\n"


_NO_SPLIT = r"(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bvs\.)(?<!\bapprox\.)"
SENTENCE_END = re.compile(_NO_SPLIT + r"(?<=[.!?])\s+(?=[A-Z(])")
LONG_CLAIM_WORDS = 60  # a first sentence longer than this is cut at its first colon
LONG_ITEM_WORDS = 40  # a bullet longer than this with 3+ semicolons becomes one bullet per item


def sentences(text: str) -> list[str]:
    """Split a statement into sentences without breaking on 'e.g.' or decimal numbers."""
    return [s.strip() for s in SENTENCE_END.split(text.strip()) if s.strip()]


def _upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def _split_outside_brackets(text: str, separator: str = ";") -> list[str]:
    """Split on a separator that is not inside parentheses (a list of items, not a list in an item)."""
    parts, depth, current = [], 0, []
    for char in text:
        depth += (char == "(") - (char == ")")
        if char == separator and depth <= 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return parts


def claim_and_bullets(statement: str) -> tuple[str, list[str]]:
    """Split an inference statement into one claim and a list of supporting bullets.

    Only the layout changes: sentences are never reworded, so every number is still the one
    that the number audit traced to results/.
    """
    parts = sentences(statement)
    claim, rest = parts[0], parts[1:]
    if len(claim.split()) > LONG_CLAIM_WORDS and ":" in claim:
        head, tail = claim.split(":", 1)
        claim, rest = head.strip() + ".", [_upper_first(tail.strip())] + rest
    bullets = []
    for part in rest:
        items = [i.strip(" .") for i in _split_outside_brackets(part) if i.strip(" .")]
        if len(part.split()) > LONG_ITEM_WORDS and len(items) >= 4:
            bullets += [_upper_first(i) + "." for i in items]
        else:
            bullets.append(part)
    return claim, bullets


def _inference_block(entries: dict, inference_id: str) -> str:
    """A quote block: bold claim, one bullet per remaining sentence, then the evidence files.

    The statement itself is not changed (see claim_and_bullets), so the number audit of
    inferences.json still covers every number shown.
    """
    e = entries[inference_id]
    claim, bullets = claim_and_bullets(e["statement"])
    loop = " **Triggers the feedback loop.**" if e["triggers_loop"] else ""
    lines = [f"> **{inference_id}.** **{claim}**", ">"]
    lines += [f"> - {p}" for p in bullets]
    if loop:
        lines += [">", f"> {loop.strip()}"]
    lines += [">", f"> *Evidence:* {e['evidence']}", ""]
    return "\n".join(lines)


def _table(df: pd.DataFrame) -> str:
    """Plain pipe table (no tabulate dependency)."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines) + "\n"


def _load(name: str) -> dict:
    return logbook.load_metrics(name)


def _family(column: str) -> str:
    """Which of the six variable families a column of the data dictionary belongs to."""
    if column in ("country", "iso_code", "year", "population", "gdp", "gdp_pc"):
        return "Identity and economy"
    if column in ("energy_per_capita", "energy_per_gdp"):
        return "Primary energy"
    if column.endswith("_share_elec"):
        return "Electricity mix (% of generation)"
    if column.endswith("_electricity") or column in ("electricity_generation",):
        return "Electricity generated"
    if column in ("greenhouse_gas_emissions", "carbon_intensity_elec", "ghg_pc"):
        return "Emissions and carbon intensity"
    if "_prod_pc" in column:
        return "Fossil production per person (to 2016)"
    return "Other"


def _families_table(dictionary: pd.DataFrame) -> pd.DataFrame:
    """One row per variable family: how many columns, which ones, which units."""
    d = dictionary.copy()
    d["family"] = d["column"].map(_family)
    d.loc[d["column"] == "per_capita_electricity", "family"] = "Electricity generated"
    rows = []
    for family in FAMILY_ORDER:
        sub = d[d["family"] == family]
        if sub.empty:
            continue
        # drop the shared suffix for readability, but never from per_capita_electricity
        names = [
            c if c == "per_capita_electricity" else re.sub(r"(_share_elec|_electricity)$", "", c)
            for c in sub["column"]
        ]
        units = [u for u in dict.fromkeys(sub["unit"]) if u != "-"]
        rows.append((family, len(sub), ", ".join(names), "; ".join(units)))
    return pd.DataFrame(rows, columns=["Family", "n", "Columns", "Unit"])


def _checks(items: list[tuple[bool, str]]) -> str:
    """Checkbox lines of the disclosure form: '- [x] text' ticked, '- [ ] text' not."""
    return "\n".join(f"- [{'x' if ticked else ' '}] {text}" for ticked, text in items) + "\n"


def _disclosure_form(name: str, roll: str, contribution: str, ai_use: dict) -> str:
    """One member's 'Project & Report AI Disclosure Statement', in the course form's layout.

    Sections 1-4 follow the project record (an AI agent wrote the code and drafted the text).
    The tools and the section 5 statement are each member's own, from config.AI_USE; the
    form's standard certification is not used, because it does not match sections 1 and 4.
    """
    tool = ai_use["code"]
    analysis_tools = f"{ai_use['code']}; {ai_use['learning']}"
    return (
        f"### AI disclosure statement: {name}\n\n"
        "DAS732 - Term 1 - 2026-27, IIITB. **Project & Report AI Disclosure Statement** "
        f"(Team {config.TEAM_NAME}, assignment A3).\n\n"
        f"**Name of Student:** {name}\n\n"
        f"**Roll Number:** {roll}\n\n"
        f"**Role in the project:** {contribution}\n\n"
        "**1. Data Processing and Python Code Generation**\n\n"
        f"- **Tool(s) Used:** {tool}.\n"
        "- **Specific Applications:**\n"
        + _checks(
            [
                (False, "None"),
                (True, "Data cleaning, filtering, or restructuring scripts (Pandas / NumPy)"),
                (
                    True,
                    "Plot/Chart generation boilerplate (Matplotlib / Seaborn / Plotly)",
                ),
                (True, "Statistical calculation code (SciPy / Statsmodels)"),
                (True, "Debugging error logs or fixing code syntax"),
            ]
        )
        + "- **Prompts Used & Modification Level:** Step-by-step requests to implement each phase "
        "of the project plan (data cleaning, features, statistics, models, figures, audits, report "
        "generator). The agent wrote the scripts; the team ran them and they are checked by "
        "automated tests, a number audit and a figure audit. The code has not been reviewed "
        "line by line by every team member.\n\n"
        "**2. Interactive Web Dashboards (JavaScript)**\n\n"
        "- **Tool(s) Used:** None.\n"
        "- **Specific Applications:**\n"
        + _checks([(True, "None")])
        + "- **Description of AI Involvement:** No JavaScript was written. The choropleth maps are "
        "built from Python with plotly.\n\n"
        "**3. Visual Analytics Intelligence Tooling (Tableau)**\n\n"
        "- **Tool(s) Used:** None in A3.\n"
        "- **Specific Applications:**\n"
        + _checks([(True, "None")])
        + "- **Description of AI Involvement:** Tableau was used in A1 only; A1 has its own "
        "disclosure statements.\n\n"
        "**4. Report Writing, Data Analysis, and Documentation**\n\n"
        f"- **Tool(s) Used:** {analysis_tools}.\n"
        "- **Specific Applications:**\n"
        + _checks(
            [
                (False, "None"),
                (True, "Outlining the structure of the data analysis report"),
                (
                    True,
                    "Drafting descriptions of visual patterns, trends, or dashboard anomalies",
                ),
                (
                    True,
                    "Translating statistical findings into non-technical stakeholder language",
                ),
                (True, "Proofreading, tone refinement, and formatting text"),
                (True, "Generating inline JSDoc or Python docstrings / comments"),
            ]
        )
        + "- **Description of AI Involvement:** The agent drafted the report, the slides and the "
        "speaker notes from the files in `results/` (the report is generated by `src/report.py`, "
        "so every number is read from those files, not typed). The text is AI-drafted, not only "
        "polished, and contains verbatim AI text throughout. The team has not yet reviewed every "
        f"sentence. {ai_use['learning']} was used to understand the statistical methods.\n\n"
        "**5. Integrity and Originality Validation**\n\n"
        f"- **Core Logic & Analysis Statement:** {ai_use['statement']}\n"
        f"- **Link to Chat Transcripts (If applicable):** {config.AI_TRANSCRIPTS}.\n"
    )


def _hypothesis_text(inference_id: str) -> str:
    """The plan's hypothesis without its internal file reference."""
    text = config.PLAN_HYPOTHESES_ITER2[inference_id]
    text = re.sub(r"\s*\(A3_PLAN\.md[^)]*\)\.?\s*$", "", text).strip()
    return text if text.endswith(".") else text + "."


def _join(items: list[str]) -> str:
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def build() -> str:
    """Return the full report markdown."""
    reg = pd.read_csv(config.FIGURES_CSV)
    fig = FigureCounter(reg)
    cite = Citations()
    inf = json.loads(config.INFERENCES_JSON.read_text(encoding="utf-8"))

    def F(name: str) -> str:  # 'Figure n' for a figure given without its extension
        return fig.ref(name + ".png")

    def FS(*names: str) -> str:
        return fig.span(*[n + ".png" for n in names])

    p1 = pd.read_csv(config.RESULTS / "phase1_summary.csv")
    tiers = pd.read_csv(config.RESULTS / "income_tier_thresholds.csv")
    loop_tab = pd.read_csv(config.RESULTS / "loop_transformations.csv")
    loop = _load("loop_summary")
    eps = pd.read_csv(config.RESULTS / "loop_clr_eps.csv")
    skew = pd.read_csv(config.RESULTS / "loop_skew.csv")
    sanity = _load("sanity_checks")
    km1 = _load("iter1_kmeans")
    rf1 = _load("iter1_rf_metrics")
    ols1 = _load("iter1_ols")
    corr = _load("iter1_correlation_test")
    mk = _load("iter1_mk_global")
    change = _load("iter1_change_summary")
    stab = _load("iter2_stability")
    rfc = _load("iter2_rf_comparison")
    loglog = _load("iter2_loglog")
    kw = _load("iter2_kw")
    prod = _load("iter2_producers")
    covid = _load("iter2_covid")
    sil = _load("iter2_silhouette_compare")
    counts = pd.read_csv(config.RESULTS / "iter2_decoupling_counts.csv").set_index("income_tier")
    names = pd.read_csv(config.RESULTS / "archetype_names.csv")
    dictionary = pd.read_csv(config.RESULTS / "data_dictionary.csv")
    has_forecast = (config.RESULTS / "iter2_forecast_metrics.csv").exists() and "I2-6" in inf
    fm = pd.read_csv(config.RESULTS / "iter2_forecast_metrics.csv") if has_forecast else None

    raw_row = p1.iloc[0]
    iso_row = p1.iloc[1]
    clean_row = p1[p1["stage"].str.startswith("After coverage")].iloc[0]
    balanced_row = p1[p1["stage"].str.startswith("Balanced")].iloc[0]
    n_aggregates = int(raw_row["countries"]) - int(iso_row["countries"])
    clr_default = eps[eps["eps"] == config.CLR_EPS].iloc[0]
    clr_others = eps[eps["eps"].notna() & (eps["eps"] != config.CLR_EPS)]
    eps_text = ", ".join(
        f"ε = {r.eps:g}: silhouette {r.silhouette_at_k_chosen:.2f}, ARI {r.ari_vs_default_eps:.2f}"
        for r in clr_others.itertuples()
    )
    all_row = counts.loc["All"]
    low_label = config.INCOME_TIER_LABELS[0]
    sil_k_iter1 = next(
        r["silhouette"]
        for r in sil["rows"]
        if r["space"].startswith("Iteration 1") and f"k = {stab['k']}" in r["space"]
    )
    a1_panels = config.A1_COMPLETE_CASE_PANELS
    a1_fossil = config.A1_FOSSIL_SHARE_PCT
    a1_years = config.A1_FOSSIL_YEARS
    last_test_year = config.PRE2019_MAX_YEAR + 1, config.YEAR_END

    if has_forecast:
        mean_mae = fm.groupby("method")["mae"].mean()
        per_group = fm.pivot(index="group", columns="method", values="mae")
        wins = {m: int((per_group[m] < per_group["naive"]).sum()) for m in FORECAST_LABELS}
        best = min(FORECAST_LABELS, key=lambda m: mean_mae[m])
        n_groups = len(per_group)
        wins_text = ", ".join(
            f"{FORECAST_LABELS[m]} in {wins[m]}" for m in sorted(wins, key=lambda m: -wins[m])
        )
    else:
        mean_mae, wins, best, n_groups, wins_text = None, {}, None, 0, ""

    s = []
    add = s.append

    # ------------------------------------------------------------------ cover
    add("# The Energy Transition, Unrolled: A Two-Iteration Visual Analytics Workflow\n")
    add(
        "**DAS732 Data Visualization · Programming Assignment 3 (A3)**\n\n"
        f"**Team {config.TEAM_NAME}** · International Institute of Information "
        "Technology Bangalore · Term 1 2026-27\n"
    )
    add(_table(pd.DataFrame(config.TEAM, columns=["Team member", "Roll no.", "Modules led"])))
    add(
        "Dataset: *World Energy Consumption* (Our World in Data), the only data source. "
        "Tools: Python 3.13 and one reproducible notebook (`notebooks/A3_workflow.ipynb`). "
        f"Date: {datetime.date.today():%d %B %Y}.\n"
    )
    add("<!-- pagebreak -->\n")
    add("<!-- toc -->\n")

    # ------------------------------------------------------------------ executive summary
    add("## Executive summary\n")
    add(f"**Question.** {config.RESEARCH_QUESTION}\n")
    add(
        "**Approach.** We ran the visual analytics process of Keim et al. twice on one dataset "
        "(Our World in Data, no supplementary data), using statistics, unsupervised and "
        f"supervised learning. Iteration 1 analysed a raw 2018 snapshot of {km1['n']} "
        "countries and exposed four defects of that representation. A feedback loop then "
        "changed the unit of analysis from a country in one year to a country's path "
        f"({loop['panel_rows']:,} country-year rows became {loop['rows_after']} country "
        "rows).\n"
    )
    add("**Findings.**\n")
    add(
        f"- Energy use per person rises with income across countries (elasticity "
        f"{loglog['slope']:.2f}, 95% CI {loglog['slope_ci95_low']:.2f}–"
        f"{loglog['slope_ci95_high']:.2f}), yet over time {all_row['absolute decoupling']} of "
        f"{all_row['All']} countries cut it while GDP per person grew, mostly outside the "
        f"{low_label} income tier."
    )
    add(
        f"- Country paths fall into {stab['k']} transition archetypes: stable (mean ARI "
        f"{stab['ari_mean']:.2f}) but weakly separated (silhouette {stab['silhouette']:.2f}), "
        "a partition of a continuum."
    )
    add(
        f"- Income, growth and fossil production do not predict grid carbon intensity "
        f"(cross-validated R² {rf1['r2_mean']:.2f}); fossil producers are not significantly "
        f"dirtier (p = {prod['p']:.2f})."
    )
    if has_forecast:
        add(
            f"- On {last_test_year[0]}–{last_test_year[1]}, {FORECAST_LABELS[best]} had the "
            f"lowest mean error ({mean_mae[best]:.2f} vs {mean_mae['naive']:.2f} pp for the naive "
            "last value), but three test years show no reliable advantage.\n"
        )
    add(
        f"**Limits.** GDP ends in {config.GDP_LAST_YEAR}, and all results are associations, "
        "not causal effects.\n"
    )

    # ------------------------------------------------------------------ 1
    add("## 1. Introduction and research question\n")
    add(f"> **{config.RESEARCH_QUESTION}**\n")
    add(
        f"The question follows on from our A1 visual exploration {cite('a1')} (Appendix B). "
        "A1 found that the global energy mix barely moved: the fossil share of primary energy "
        f"fell only {a1_fossil[0] - a1_fossil[1]:.1f} percentage points between {a1_years[0]} "
        f"and {a1_years[1]} ({a1_fossil[0]}% to {a1_fossil[1]}%) while supply grew "
        f"{config.A1_SUPPLY_GROWTH_PCT}%. It also found that national income predicts how "
        "*much* energy a country uses far better than how *clean* it is, and that the "
        "electricity grid is the one part of the system visibly in motion. A1 was descriptive: "
        "it drew charts of complete-case panels. A3 adds statistical tests, unsupervised and "
        "supervised models, and a feedback loop in which what the first iteration learns "
        "reshapes the data for a second iteration, following the visual analytics process of "
        f"Keim et al. {cite('keim')}.\n"
    )
    a1_table = pd.DataFrame(
        [
            (
                "Section A: the global energy mix, 1990–2022",
                "Does a flat world total hide movement by country?",
                "§5.2 (I1-3), §7.3 (I2-3)",
            ),
            (
                "Figure 5: linear versus logarithmic axis, same series",
                "Do raw scales mislead statistics and models, and what do logs change?",
                "§5.1 (I1-1), §6, §7.2 (I2-2)",
            ),
            (
                "Section B: income, renewable share and consumption",
                "Does income still predict how much energy is used, and how clean the grid is?",
                "§7.1–7.2 (I2-1, I2-2), §7.5 (I2-5)",
            ),
            (
                "Section C: electricity decarbonisation and substitution, 2000–2022",
                "Which countries are moving, and in which direction?",
                "§5.2 (I1-3), §7.3 (I2-3), §7.6 (I2-6)",
            ),
        ],
        columns=["A1 finding", "Question it raised in A3", "Where A3 answers it"],
    )
    add(_tcap("a1", "From the A1 exploration to the questions of A3."))
    add(_table(a1_table))
    add(
        "**How to read this report.** Sections 2–4 describe the data, the workflow and the "
        "data handling. Section 5 is iteration 1, Section 6 the feedback loop and Section 7 "
        "iteration 2; both iterations follow the same pattern (visualize, analyse, draw "
        "knowledge). Section 8 answers the research question. Inferences are numbered I1-1 to "
        "I1-4 and I2-1 to I2-6; the numbers are labels, not an order. Every analysis is "
        "tagged with its type from task 1 of the brief: **[Statistics]** trend, correlation, "
        "regression and group tests; **[Unsupervised]** K-means, PCA and Gaussian mixtures; "
        "**[Supervised]** Random Forest regression and time-series forecasting.\n"
    )

    # ------------------------------------------------------------------ 2
    add("## 2. Dataset\n")
    add(
        f"The only input is OWID's *World Energy Consumption* file {cite('owid')}. It holds "
        f"{int(raw_row['rows']):,} rows and {config.RAW_SHAPE[1]} columns for "
        f"{int(raw_row['countries'])} entities over the years {raw_row['years']}. "
        f"{int(iso_row['countries'])} of the entities are countries or territories with an ISO "
        f"code and {n_aggregates} are aggregates such as regions and income groups. The unit "
        "of observation is a country-year. The file describes primary energy by source, "
        "electricity generation and its mix, grid carbon intensity, GDP and population.\n"
    )
    add(
        f"We keep {len(dictionary)} columns, raw and derived, in six families "
        f"({_tref('families')}); `results/data_dictionary.csv` lists each one with its "
        "description and unit.\n"
    )
    add(
        _tcap(
            "families",
            "Variable families in the working table (the suffixes `_share_elec` and "
            "`_electricity` are left out of the column names).",
        )
    )
    add(_table(_families_table(dictionary)))
    add("Six properties of the file shape every later choice:\n")
    add(
        f"- **Aggregates sit beside countries.** {n_aggregates} of {int(raw_row['countries'])} "
        "entities are regions, income groups or other aggregates. They are dropped, because "
        "otherwise every total would double count.\n"
        f"- **GDP ends in {config.GDP_LAST_YEAR}.** Every income-based result stops there.\n"
        f"- **The electricity mix is dense only from {config.YEAR_START}, and the last year, "
        f"{config.RAW_YEAR_RANGE[1]}, covers about half of the countries.** The analysis window "
        f"is {config.YEAR_START}–{config.YEAR_END}.\n"
        f"- **Fossil production is listed only for main producers from "
        f"{config.PRODUCER_LAST_FULL_YEAR + 1}.** Producer features use "
        f"{config.PRODUCER_YEARS[0]}–{config.PRODUCER_YEARS[1]} only.\n"
        "- **Shares are compositional.** The eight electricity shares sum to 100%, so they are "
        "not independent numbers (Section 6).\n"
        "- **Some series are interpolated or modelled by OWID.** We cannot audit them without "
        "external data; Qatar's GDP growth, for example, looks implausible and is never used "
        "as an example.\n"
    )
    add(
        f"{F('iter1_missingness_heatmap')} shows where the data are missing. The gaps form "
        "whole blocks rather than scattered cells: they are structural, which is why filling "
        "them would mean extrapolating.\n"
    )
    add(fig.place("iter1_missingness_heatmap.png"))
    add(
        "**Supplementary data: none.** No external dataset was joined, for three reasons. A "
        "single source has one set of definitions, years and country codes; the whole workflow "
        "reruns from one CSV; and the brief asks for supplementary data only 'if any'. Region "
        "and income classifications (for example World Bank groups) would have been the obvious "
        "additions. Instead, income tiers are derived from the dataset itself as quartiles of "
        f"each country's mean GDP per person over 2000–02 ({_tref('tiers')}). They are "
        "data-derived groups, not official classifications.\n"
    )
    tiers_show = tiers.copy()
    tiers_show["gdp_pc_from"] = tiers_show["gdp_pc_from"].map(lambda v: f"{v:,.0f}")
    tiers_show["gdp_pc_to"] = tiers_show["gdp_pc_to"].map(lambda v: f"{v:,.0f}")
    tiers_show.columns = ["Tier", "GDP per person from ($)", "to ($)", "Countries"]
    add(_tcap("tiers", "Income tiers (quartiles of mean GDP per person, 2000–02)."))
    add(_table(tiers_show))

    # ------------------------------------------------------------------ 3
    add("## 3. The visual analytics workflow\n")
    add(
        f"Keim et al. {cite('keim')} describe visual analytics as a loop between data, "
        f"visualization, models and knowledge ({F('workflow')}a): the generic diamond has "
        "two-way edges, lets each stage iterate on itself, and closes with a feedback loop "
        f"from knowledge back to data. Drawn that way, it hides the order in which things "
        f"actually happened. {F('workflow')}b therefore *unrolls* our application: every "
        "module is one node, coloured by its diamond stage, in the order it ran. Each "
        "iteration goes from data to an exploratory visualization and then splits into three "
        "lanes, [Statistics], [Unsupervised] and [Supervised]. In each lane a model is "
        "followed by a visualization of its output and then by the knowledge drawn from it. "
        "Iteration 1's four inferences reach iteration 2's data through a single forward "
        "edge labelled *Feedback loop*, which carries the four transformations of Section 6. "
        "The unrolled chain has no self-loops and no back-edges.\n"
    )
    add("<!-- pagebreak -->\n")
    add(fig.place("workflow.png"))
    modules = pd.DataFrame(
        [
            (
                "D1 Data",
                "drop aggregates; 2000–2021 window; within-country interpolation; coverage rule",
                "A clean country panel is the precondition for every count, map and model.",
            ),
            (
                "V1 Visualization",
                "missingness, global mix, distributions, scatter, correlations, map, change",
                "See the data's shape, skew, gaps and geography before modelling it.",
            ),
            (
                "M1 Models",
                "[Statistics] Mann-Kendall, OLS + Breusch-Pagan; [Unsupervised] K-means + PCA; "
                "[Supervised] Random Forest",
                "Baseline models on raw scales, so their failures can be diagnosed.",
            ),
            (
                "K1 Knowledge",
                "I1-1..I1-4",
                "Each inference names a defect of the raw representation.",
            ),
            (
                "Feedback loop",
                "log1p; CLR; trajectories; income tiers + history",
                "Each transformation answers one inference (Section 6).",
            ),
            (
                "D2 Data",
                "one row per country; log and CLR columns; pre-2019 model table",
                "The unit of analysis becomes a country's path.",
            ),
            (
                "V2 Visualization",
                "decoupling quadrant, tier box plots, log-log fit, slope chart, archetype "
                "heatmap / map / small multiples, forecasts",
                "Views of change, not of a single year.",
            ),
            (
                "M2 Models",
                "[Statistics] log-log OLS (HC3), Kruskal-Wallis + Holm, Mann-Kendall; "
                "[Unsupervised] K-means vs diagonal GMM; [Supervised] RF v2, Holt / ARIMA",
                "Re-model on the new representation with the same validation design.",
            ),
            (
                "K2 Knowledge",
                "I2-1..I2-6",
                "Answers to the research question, including negative results.",
            ),
        ],
        columns=["Module", "What it does", "Why"],
    )
    add(_tcap("modules", "Modules of the workflow and the rationale for each."))
    add(_table(modules))
    add(
        "All steps run from one notebook with `random_state = 42`, using pandas, scikit-learn "
        f"{cite('sklearn')}, statsmodels {cite('statsmodels')}, matplotlib and plotly. "
        f"{_tref('method_chart')} states, for each question, the analytics method and the "
        "visual encoding we chose for it; each figure also carries its own *Why this chart* "
        "sentence.\n"
    )
    method_chart = pd.DataFrame(
        [
            (
                "How are the variables distributed and related?",
                f"skewness; Pearson and Spearman correlation; OLS with the Breusch–Pagan test "
                f"{cite('bp')}",
                "histograms, bubble scatter, paired heatmaps, residual plot",
                "§5.1",
            ),
            (
                "Did the low-carbon share move, when and where?",
                f"Mann–Kendall trend test {cite('mann')} with the Hamed–Rao correction "
                f"{cite('hamed')}; Sen's slope {cite('sen')}; change and rank change",
                "stacked area, choropleth map, histogram with rank–rank scatter",
                "§5.2",
            ),
            (
                "Which countries have alike grids?",
                f"K-means {cite('lloyd')}, PCA, silhouette {cite('silhouette')}",
                "PCA scatter with loadings, categorical map",
                "§5.3",
            ),
            (
                "Can grid carbon intensity be predicted without leaking the mix?",
                f"Random Forest {cite('breiman')} with 5-fold cross-validation; permutation "
                "importance",
                "predicted-vs-actual scatter, sorted bars, diverging map",
                "§5.4",
            ),
            (
                "Does a transformation fix a defect?",
                f"log1p; centred log-ratio {cite('aitchison')}; one row per country",
                "before/after pairs of the same view",
                "§6",
            ),
            (
                "Does energy decouple from GDP, and does it differ by income tier?",
                f"growth difference (CAGR); Kruskal–Wallis {cite('kw')} with Holm-corrected "
                f"pairs {cite('holm')}; log-log OLS with HC3 errors {cite('hc3')}",
                "growth-vs-growth scatter with 45° line, box plot with points, slope chart, "
                "log-log fit",
                "§7.1–7.2",
            ),
            (
                "What shapes do transition paths take?",
                f"K-means against a diagonal Gaussian mixture {cite('em')}; stability by "
                f"adjusted Rand index {cite('ari')}",
                "model-selection panels, centroid heatmap, map, small multiples",
                "§7.3",
            ),
            (
                "Are producers dirtier; do history features help; does a trend beat naive?",
                f"Mann–Whitney test {cite('mw')}; RF v1 against v2 on the same folds, SHAP "
                f"{cite('shap')}; Holt {cite('holt')}, ARIMA and naive forecasts {cite('fpp3')} "
                "with a time split",
                "box plot with points, paired bars, beeswarm, forecast panels",
                "§7.4–7.6",
            ),
        ],
        columns=["Question", "Analytics method", "Visual encoding", "Section"],
    )
    add(_tcap("method_chart", "From question to method to chart."))
    add(_table(method_chart))

    # ------------------------------------------------------------------ 4
    add("## 4. Data handling (beyond A1)\n")
    add(
        f"A1 used complete-case panels of {a1_panels[0]}, {a1_panels[1]} and {a1_panels[2]} "
        "countries and no imputation. A3 keeps every country it defensibly can and documents "
        f"each step (`results/data_notes.md`). {_tref('funnel')} shows how the file narrows "
        "from the raw rows to the analysis panels.\n"
    )
    funnel = p1.copy()
    funnel["rows"] = funnel["rows"].map(lambda v: f"{int(v):,}")
    funnel.columns = ["Stage", "Rows", "Countries or entities", "Years"]
    add(_tcap("funnel", "From the raw file to the analysis panels."))
    add(_table(funnel))
    add("What each step did to the data:\n")
    notes = (config.RESULTS / "data_notes.md").read_text(encoding="utf-8")
    bullets = [ln for ln in notes.splitlines() if ln.startswith("- ")]
    add("\n".join(bullets) + "\n")
    add(
        "\nThree principles sit behind these steps. Nothing is extrapolated: interpolation runs "
        "only within a country along time, and the analysis windows handle missingness. Every "
        "count is of countries, never aggregates. World totals use a fixed panel so that a "
        "country entering the data cannot look like growth.\n"
    )
    add(
        f"After these steps the clean panel has {int(clean_row['rows']):,} country-years for "
        f"{int(clean_row['countries'])} countries (A1: at most {a1_panels[1]}); world totals "
        f"use a balanced panel of {int(balanced_row['countries'])} countries. Sanity checks: "
        f"{sanity['duplicate_country_years']} duplicate country-years, "
        f"{sanity['negative_cells']} negative cells, mix sums between "
        f"{sanity['mix_sum_min']:.1f}% and {sanity['mix_sum_max']:.1f}%.\n"
    )

    # ------------------------------------------------------------------ 5
    add("<!-- pagebreak -->\n")
    add("## 5. Iteration 1: the raw 2018 snapshot\n")
    add(
        "Iteration 1 deliberately uses the data as it comes: one year (2018, the last year "
        "with GDP), raw units and raw percentage shares. Its purpose is to find out what "
        "this representation gets wrong.\n"
    )
    add("### 5.1 [Statistics] Levels: how skewed and how related are the variables?\n")
    add(
        f"{F('iter1_distributions')} shows how four variables are distributed across countries "
        f"in 2018, on raw scales. {F('iter1_gdp_vs_energy_linear')} plots GDP against energy "
        f"use per person. GDP and energy per person are strongly associated "
        f"(Pearson r = {corr['pearson_r']:.2f}, Spearman ρ = {corr['spearman_rho']:.2f}, "
        f"n = {corr['n']}). The gap between the two coefficients is a first sign that a few "
        f"extreme countries drive the linear measure, so we fit an ordinary least squares "
        f"line and read its residuals in {F('iter1_ols_residuals')}.\n"
    )
    for f in [
        "iter1_distributions.png",
        "iter1_gdp_vs_energy_linear.png",
        "iter1_ols_residuals.png",
    ]:
        add(fig.place(f))
    add(_inference_block(inf, "I1-1"))
    add("### 5.2 [Statistics] Change: when and where did the low-carbon share move?\n")
    add(
        f"{F('iter1_global_mix_area')} shows world electricity generation by source over "
        f"{mk['years']}, summed over a fixed panel of countries. {F('iter1_lowcarbon_choropleth_2018')} "
        f"maps each country's low-carbon share in 2018, and {F('iter1_change_2000_2018')} shows "
        "how far each country moved between 2000–02 and 2016–18. The global low-carbon share "
        f"of electricity has no statistically significant monotonic trend over {mk['years']} "
        f"(Mann–Kendall p = {mk['p']:.3f}; Hamed–Rao p = {mk['p_hamed_rao']:.3f}, which "
        f"corrects for autocorrelation; Sen's slope {mk['sen_slope']:+.2f} pp/yr).\n"
    )
    for f in [
        "iter1_global_mix_area.png",
        "iter1_lowcarbon_choropleth_2018.png",
        "iter1_change_2000_2018.png",
    ]:
        add(fig.place(f))
    add(_inference_block(inf, "I1-3"))
    add("### 5.3 [Unsupervised] K-means and PCA on raw shares\n")
    add(
        f"We ran K-means on the 8 standardised mix shares and 3 intensities (n = {km1['n']} "
        f"countries). A rule fixed before fitting chose k: {km1['rule']}. This gives "
        f"k = {km1['k']} and a mean silhouette of {km1['silhouette']:.2f}, which Kaufman and "
        f"Rousseeuw {cite('kaufman')} call {km1['silhouette_band']} structure. The clusters "
        "largely re-label each country's dominant source (adjusted Rand index "
        f"ARI = {km1['ari_vs_dominant_source']:.2f}). {F('iter1_kmeans_pca')} projects the "
        f"countries onto two principal "
        f"components and {F('iter1_kmeans_map')} maps the clusters.\n"
    )
    for f in ["iter1_kmeans_pca.png", "iter1_kmeans_map.png"]:
        add(fig.place(f))
    add(_inference_block(inf, "I1-2"))
    add("### 5.4 [Supervised] Random Forest for grid carbon intensity\n")
    add(
        f"A Random Forest {cite('breiman')} (500 trees, 5-fold cross-validation, n = {rf1['n']}) "
        "predicts 2018 grid carbon intensity from income, energy use, population and 2016 "
        "fossil production. **Leakage guard:** carbon intensity is computed from the "
        "electricity mix, so no mix share, mix-derived or emissions column may be a feature; "
        "`models.assert_no_leakage` checks every feature name before each fit. Result: "
        f"R² {rf1['r2_mean']:.2f} ± {rf1['r2_sd']:.2f} and MAE {rf1['mae_mean']:.0f} gCO2/kWh, "
        f"against {rf1['baseline_mae_mean']:.0f} for a mean predictor. "
        f"{F('iter1_rf_pred_vs_actual')} compares predictions with actual values and "
        f"{F('iter1_rf_residual_map')} maps "
        "the errors.\n"
    )
    for f in [
        "iter1_rf_pred_vs_actual.png",
        "iter1_rf_residual_map.png",
    ]:
        add(fig.place(f))
    add(_inference_block(inf, "I1-4"))
    add("### 5.5 What iteration 1 taught us\n")
    add(
        "The raw snapshot misleads in four ways. Its scales are skewed (I1-1), its percentage "
        "shares are treated as independent numbers (I1-2), a single year hides change (I1-3) "
        "and a model without history or context learns little (I1-4). Section 6 answers each "
        "with one transformation.\n"
    )

    # ------------------------------------------------------------------ 6
    add("## 6. The feedback loop: from inferences to a transformed dataset\n")
    add(
        "Each iteration 1 inference names a defect, and each defect gets one transformation "
        f"({_tref('loop')}). Together they change the scale of the variables, the geometry of "
        "the mix and, most importantly, the unit of analysis.\n"
    )
    lt = loop_tab[["inference", "transformation", "what_changes", "figure"]].copy()
    lt.columns = ["Inference", "Transformation", "What changes", "Before/after figure"]
    add(_tcap("loop", "Inference → transformation."))
    add(_table(lt))
    add(
        f"\n**Why this is a substantial transformation.** The unit of analysis changes from "
        f"*{loop['unit_before']}* to *{loop['unit_after']}*: {loop['panel_rows']:,} country-year "
        f"rows become {loop['rows_after']} country rows, and {loop['feature_cols_before']} "
        f"snapshot features become {loop['feature_cols_after']} columns, most built from "
        f"several years. The largest absolute skewness falls from {loop['max_abs_skew_before']:.2f} "
        f"to {loop['max_abs_skew_after']:.2f}. The mix changes from {loop['mix_before']} to "
        f"{loop['mix_after']}.\n"
    )
    add(
        f"\n**CLR and its ε.** Shares that sum to 100% are compositional: their correlations "
        f"are partly forced by the constant sum, and Euclidean distances on raw percentages "
        f"overweight the large sources {cite('aitchison')}. The centred log-ratio "
        f"clr(x) = log(x + ε) − mean(log(x + ε)) compares ratios between sources. "
        f"ε = {config.CLR_EPS:g} pp handles zero shares; the result is not sensitive to it "
        f"({eps_text}; silhouette at the default {clr_default.silhouette_at_k_chosen:.2f}).\n"
    )
    add(
        "\n**Two trajectory tables.** A descriptive table uses endpoints up to 2019–21 for "
        "visuals; a model table uses no year after 2018, and its builder raises an error if "
        "given later data, so the Random Forest v2 and the 2019–21 forecast cannot see the "
        "future.\n"
    )
    add(
        f"{_tref('compare')} lists what changed; {F('loop_skew_before_after')} "
        f"shows the effect of log1p on skew ({_tref('skew')}) and "
        f"{F('loop_clr_before_after')} shows the effect of the CLR on the geometry of the "
        "mix.\n"
    )
    for f in [
        "loop_skew_before_after.png",
        "loop_clr_before_after.png",
    ]:
        add(fig.place(f))
    skew_show = skew.copy()
    skew_show.columns = ["Variable", "n", "Skew (raw)", "Skew (log1p)"]
    add(_tcap("skew", "Skewness before and after log1p (2018)."))
    add(_table(skew_show))
    add(
        "Iteration 2 tests six hypotheses taken from our plan, which was written before the "
        "analysis. Each one opens its subsection in Section 7, and Section 8 reports which "
        "ones the data did not support.\n"
    )

    # ------------------------------------------------------------------ 7
    add("<!-- pagebreak -->\n")
    add("## 7. Iteration 2: trajectories, archetypes and re-modelling\n")
    add(
        f"Iteration 2 starts from the transformed data: {loop['rows_after']} countries, one "
        f"row each, in the four income tiers of {_tref('tiers')}. All results are associations "
        "between countries or over time.\n"
    )
    add("### 7.1 [Statistics] Decoupling of energy from GDP, by income tier\n")
    add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-1')}\n")
    add(
        "Decoupling = growth of GDP per person minus growth of energy per person (CAGR, "
        "2000–02 to 2016–18). *Absolute* decoupling means GDP rose while energy per person "
        "fell; *relative* means both rose but energy more slowly. Differences between income "
        f"tiers use the Kruskal–Wallis test {cite('kw')} with Holm-corrected pairwise "
        f"comparisons {cite('holm')}. {F('iter2_decoupling_quadrant')} classifies every "
        f"country, {F('iter2_decoupling_by_tier')} compares the tiers and "
        f"{F('iter2_slope_lowcarbon_by_income')} shows the low-carbon share of each tier at "
        "both ends of the window.\n"
    )
    for f in [
        "iter2_decoupling_quadrant.png",
        "iter2_decoupling_by_tier.png",
        "iter2_slope_lowcarbon_by_income.png",
    ]:
        add(fig.place(f))
    add(_inference_block(inf, "I2-1"))
    add("### 7.2 [Statistics] Income elasticity of energy on log scales\n")
    add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-2')}\n")
    add(
        "We regress log energy per person on log GDP per person with heteroscedasticity-robust "
        f"HC3 standard errors {cite('hc3')}; the slope is an elasticity. "
        f"{F('iter2_loglog_gdp_energy')} shows the fit.\n"
    )
    add(fig.place("iter2_loglog_gdp_energy.png"))
    add(_inference_block(inf, "I2-2"))
    add("### 7.3 [Unsupervised] Transition archetypes\n")
    add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-3')}\n")
    add(
        f"Countries are clustered on {len(config.ARCHETYPE_COLS)} standardised features: "
        f"{len(config.ARCHETYPE_TRAJECTORY_COLS)} trajectory features (growth, decoupling, "
        f"change in the low-carbon, coal and solar+wind shares, carbon-intensity change, "
        f"slope) and the {len(config.ARCHETYPE_CLR_COLS)} CLR mix coordinates. Small states "
        "(< 1 M people) are left out of the fit and assigned to the nearest centroid "
        f"afterwards. K-means {cite('lloyd')} and a diagonal-covariance Gaussian mixture "
        f"{cite('em')} are compared for k = 3..7 by a rule fixed in advance "
        f"({config.ARCHETYPE_METHOD_RULE}); K-means with k = {stab['k']} is chosen. "
        "Archetype names follow a rule too: the source with the largest positive CLR "
        "centroid, plus the direction of the archetype's Mann–Kendall trend "
        f"({_tref('archetypes')}). The source word names the source that is most "
        "over-represented relative to the average country, not necessarily the largest "
        "share in every member: a 'Gas grids' country can still generate mostly from coal. "
        f"{F('iter2_k_selection')} shows the model selection. "
        f"{F('iter2_archetype_profiles')} profiles each archetype, {F('iter2_archetype_map')} "
        f"maps them and {F('iter2_archetype_small_multiples')} shows each group's path.\n"
    )
    nm = names[
        [
            "archetype",
            "short_name",
            "n_with_small_states",
            "sen_slope_pp_per_yr",
            "example_countries",
        ]
    ].copy()
    nm["archetype"] = "A" + nm["archetype"].astype(str)
    nm["sen_slope_pp_per_yr"] = nm["sen_slope_pp_per_yr"].map(lambda v: f"{v:+.2f}")
    nm["example_countries"] = nm["example_countries"].str.replace(";", ",")
    nm.columns = [
        "Archetype",
        "Name (rule-based)",
        "Countries",
        "Sen slope (pp/yr)",
        "Largest members",
    ]
    add(
        _tcap(
            "archetypes",
            "The archetypes. Counts include small states assigned after the fit; the "
            "profile heatmap counts only the countries in the fit. Names follow the CLR rule "
            "above (most over-represented source), not each member's largest source.",
        )
    )
    add(_table(nm))
    for f in [
        "iter2_k_selection.png",
        "iter2_archetype_profiles.png",
        "iter2_archetype_map.png",
        "iter2_archetype_small_multiples.png",
    ]:
        add(fig.place(f))
    add(_inference_block(inf, "I2-3"))
    add("### 7.4 [Statistics] Are fossil producers stuck with dirty grids?\n")
    add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-4')}\n")
    add(
        "We compare the 2018 grid carbon intensity of fossil producers with all other "
        f"countries using the Mann–Whitney test {cite('mw')} and the rank-biserial correlation "
        f"as effect size. {F('iter2_producers_carbon')} shows both groups.\n"
    )
    add(fig.place("iter2_producers_carbon.png"))
    add(_inference_block(inf, "I2-4"))
    add("### 7.5 [Supervised] Random Forest v2\n")
    add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-5')}\n")
    add(
        f"RF v2 adds the history and context features asked for by I1-4 to the iteration 1 "
        f"features and is scored on the same {rfc['n']} countries and the same folds as a "
        f"re-scored v1 ({rfc['n_dropped_from_iter1']} iteration 1 countries lack trajectory "
        "data). The leakage guard is re-run on the new features. A log transform would not "
        "change a Random Forest (trees split on ranks), so any change comes from the new "
        "features, not from rescaling. Importance is read two ways: held-out permutation "
        f"importance and SHAP values {cite('shap')} from a forest refitted on all rows (for "
        f"explanation only). {F('iter2_rf_improvement')} compares the models and "
        f"{F('iter2_shap_summary')} shows the "
        "direction of each feature's effect.\n"
    )
    add(fig.place("iter2_rf_improvement.png"))
    add(fig.place("iter2_shap_summary.png"))
    add(_inference_block(inf, "I2-5"))
    if has_forecast:
        add(f"### 7.6 [Supervised] Forecast vs reality, {last_test_year[0]}–{last_test_year[1]}\n")
        add(f"*Hypothesis (from the plan):* {_hypothesis_text('I2-6')}\n")
        add(
            "The same clustering is re-fitted on the pre-2019 table, and each group's median "
            f"low-carbon share is forecast from {config.YEAR_START}–{config.PRE2019_MAX_YEAR} "
            "only (time-based split; the code asserts that training ends in "
            f"{config.PRE2019_MAX_YEAR} and the test years are exactly "
            f"{last_test_year[0]}–{last_test_year[1]}). Holt's linear trend {cite('holt')} "
            f"(plain and damped) and ARIMA(1,1,0) are compared with the naive last value "
            f"{cite('fpp3')} ({_tref('forecast')}, {F('iter2_forecast_vs_actual')}).\n"
        )
        mae = fm.pivot(index="group", columns="method", values="mae").round(2).reset_index()
        mae.columns = ["Group", "ARIMA(1,1,0)", "Holt", "Holt damped", "Naive"]
        add(
            _tcap(
                "forecast",
                f"Forecast MAE (pp), {last_test_year[0]}–{last_test_year[1]}.",
            )
        )
        add(_table(mae))
        add(fig.place("iter2_forecast_vs_actual.png"))
        add(_inference_block(inf, "I2-6"))

    # ------------------------------------------------------------------ 8
    add("## 8. Discussion\n")
    add("### 8.1 Answer to the research question\n")
    add(
        "*Does getting richer still mean using more energy?* Across countries, yes: energy per "
        f"person rises slightly more than proportionally with GDP per person (elasticity "
        f"{loglog['slope']:.2f}, I2-2). Over time, not necessarily: {all_row['absolute decoupling']} "
        f"of {all_row['All']} countries cut energy per person while growing (I2-1). The two "
        "statements are about different comparisons and are not in conflict.\n\n"
        "*Does it mean a dirtier grid?* No clear link. The Random Forest could not predict "
        "grid carbon intensity from income, growth or fuel production even after the feedback "
        f"loop (I1-4, I2-5), and fossil producers are not significantly dirtier (I2-4, "
        f"p = {prod['p']:.2f}). What sets a grid's carbon intensity is its mix, which reflects "
        "resources and policy choices that income does not capture.\n\n"
        "*How are countries moving?* Along a few broad paths (I2-3): the coal-enriched "
        "archetype (it includes China, the United States and Germany, whose largest sources "
        "differ) gained low-carbon share fastest; one hydro-enriched archetype lost share, "
        "and about half of its members generate mostly from oil, so this dataset cannot say "
        "why; the gas- and hydro-enriched rest were mostly flat. The flat global trend in iteration 1 "
        "(I1-3) hides these opposing movements, which is what the feedback loop was built "
        "to reveal.\n"
    )
    add("### 8.2 The ten inferences\n")
    add(
        f"{_tref('register')} lists every inference with its key number, the figures that "
        "support it and whether it triggered the feedback loop.\n"
    )
    key_numbers = {
        "I1-1": (
            "Raw per-person variables are skewed, and a straight-line fit is heteroscedastic",
            f"max skewness {loop['max_abs_skew_before']:.2f}; Breusch–Pagan "
            f"p = {ols1['breusch_pagan_p']:.3f}",
        ),
        "I1-2": (
            "K-means on raw shares re-labels each grid's dominant source",
            f"silhouette {km1['silhouette']:.2f}; ARI {km1['ari_vs_dominant_source']:.2f}",
        ),
        "I1-3": (
            "A flat world total hides large moves in opposite directions",
            f"{change['n_changed_over_threshold']} of {change['n_countries']} countries moved "
            f"more than {change['threshold_pp']:g} pp",
        ),
        "I1-4": (
            "Income, energy and producer features barely beat a mean predictor",
            f"R² {rf1['r2_mean']:.2f} ± {rf1['r2_sd']:.2f}",
        ),
        "I2-1": (
            f"Energy decouples from GDP, mostly outside the {low_label} tier",
            f"{all_row['absolute decoupling']} absolute and {all_row['relative decoupling']} "
            f"relative of {all_row['All']}; Kruskal–Wallis p = {kw['kruskal_p']:.1e}",
        ),
        "I2-2": (
            "Across countries, energy rises slightly faster than income",
            f"elasticity {loglog['slope']:.2f} (95% CI {loglog['slope_ci95_low']:.2f}–"
            f"{loglog['slope_ci95_high']:.2f})",
        ),
        "I2-3": (
            f"{stab['k']} transition archetypes, stable but weakly separated",
            f"ARI {stab['ari_mean']:.2f}; silhouette {stab['silhouette']:.2f} "
            f"(iteration 1: {sil_k_iter1:.2f})",
        ),
        "I2-4": (
            "Fossil producers are not significantly dirtier",
            f"{prod['median_in']:.0f} vs {prod['median_out']:.0f} gCO2/kWh; p = {prod['p']:.2f}",
        ),
        "I2-5": (
            "History features do not improve the Random Forest",
            f"v2 better in {rfc['folds_v2_better_mae']} of {rfc['n_folds']} folds; MAE v2 "
            f"{rfc['v2_mae_mean']:.0f}, v1 {rfc['v1_mae_mean']:.0f} gCO2/kWh",
        ),
    }
    if has_forecast:
        key_numbers["I2-6"] = (
            _upper_first(
                f"{FORECAST_LABELS[best]} has the lowest mean error, but no method beats the "
                "naive last value reliably over three test years"
            ),
            f"mean MAE {mean_mae[best]:.2f} vs naive {mean_mae['naive']:.2f} pp; groups beaten: "
            f"{wins_text} of {n_groups}; generation in 2020 "
            f"{covid['balanced_panel_generation_change_2020_pct']:+.1f}%",
        )
    register = []
    for inference_id, (finding, number) in key_numbers.items():
        figs = fig.numbers_for_inference(inference_id)
        register.append(
            (
                inference_id,
                finding,
                number,
                INFERENCE_TYPES[inference_id],
                _ranges(figs),
                "yes" if inf[inference_id]["triggers_loop"] else "no",
            )
        )
    add(_tcap("register", "Inference register."))
    add(
        _table(
            pd.DataFrame(
                register,
                columns=["ID", "Finding", "Key number", "Type", "Figures", "Triggers loop"],
            )
        )
    )
    add("### 8.3 Hypotheses the data did not support\n")
    add(
        "Several claims in our plan were guesses until the data answered them. "
        f"{_tref('unsupported')} lists every one that the data did not support; reporting "
        "them is part of testing a hypothesis.\n"
    )
    rejected = []
    for name in ("iter1_hypothesis_check.csv", "iter2_hypothesis_check.csv"):
        table = pd.read_csv(config.RESULTS / name)
        for row in table[~table["supported"]].itertuples():
            rejected.append((row.inference, row.plan_claim, row.value))
    add(_tcap("unsupported", "Plan hypotheses the data did not support."))
    add(_table(pd.DataFrame(rejected, columns=["Inference", "Plan claim", "What the data showed"])))
    add("### 8.4 What the feedback loop changed\n")
    add(
        "The loop changed the questions the models could answer more than their scores. "
        "Clustering trajectories produced groups that differ in direction of change, at the "
        "cost of a lower silhouette than the dominant-source clusters of iteration 1; the "
        "supervised model did not improve. Both are reported as found: a feedback loop is a "
        f"test of a hypothesis about the data, and some of ours were rejected ({_tref('compare')}).\n"
    )
    compare = pd.DataFrame(
        [
            ("Unit of analysis", loop["unit_before"], loop["unit_after"]),
            (
                "Rows",
                f"{loop['panel_rows']:,} country-years ({loop['rows_before']} in the snapshot)",
                f"{loop['rows_after']} countries",
            ),
            ("Feature columns", loop["feature_cols_before"], loop["feature_cols_after"]),
            (
                "Largest absolute skewness",
                f"{loop['max_abs_skew_before']:.2f}",
                f"{loop['max_abs_skew_after']:.2f}",
            ),
            ("Mix representation", loop["mix_before"], loop["mix_after"]),
            (
                f"K-means silhouette, same countries, k = {stab['k']}",
                f"{sil_k_iter1:.2f}",
                f"{stab['silhouette']:.2f}",
            ),
            (
                "Random Forest MAE (gCO2/kWh, same folds)",
                f"{rfc['v1_mae_mean']:.0f} (mean predictor {rfc['baseline_mae_mean']:.0f})",
                f"{rfc['v2_mae_mean']:.0f}",
            ),
            (
                "What became visible",
                "levels in one year, by dominant source",
                "direction and speed of change, by income tier and archetype",
            ),
        ],
        columns=["Aspect", "Iteration 1", "Iteration 2"],
    )
    add(_tcap("compare", "Iteration 1 against iteration 2."))
    add(_table(compare))
    add("### 8.5 Limitations\n")
    add("**Data**\n")
    add(
        f"- {knowledge.limitations(config.RESULTS)[0]}\n"
        "- OWID's own series contain interpolated and modelled values; we cannot audit them "
        "without external data.\n"
        f"- Producer data break after {config.PRODUCER_LAST_FULL_YEAR}; producer features use "
        f"{config.PRODUCER_YEARS[0]}–{config.PRODUCER_YEARS[1]} only.\n"
    )
    add("**Method**\n")
    add(
        "- CLR needs a pseudo-count ε for zero shares; results were checked for ε = 0.01, "
        "0.1 and 1 (Section 6).\n"
        "- Income tiers are data-derived quartiles, not official classifications; tiers set "
        "from 2000–02 GDP and growth measured from the same baseline invite regression to "
        "the mean.\n"
        f"- With {loop['rows_after']}–{km1['n']} countries the tests have limited power, and "
        f"{rfc['n_folds']} cross-validation folds are too few to test the Random Forest "
        "difference formally.\n"
        f"- The forecast has three test years and forecasts group medians, not single "
        "countries.\n"
    )
    add("**Inference**\n")
    add(
        "- All results are associations between countries or over time; none is causal.\n"
        "- Country-level patterns say nothing about households or regions inside a country.\n"
        "- Space enters only through maps and the small-state flag: no test of spatial "
        "dependence was run, so neighbouring countries are treated as independent and no "
        "regional claim is made beyond what the maps show.\n"
        f"- The archetypes partition a continuum (silhouette {stab['silhouette']:.2f}); they "
        "are descriptive labels, not natural types.\n"
    )

    # ------------------------------------------------------------------ 9
    add("## 9. Conclusion\n")
    add(
        "Iteration 1 showed that a raw 2018 snapshot misleads in four ways: skewed scales, "
        "percentage shares treated as independent numbers, a single year that hides change, "
        "and a model without context. The feedback loop answered each with a transformation, "
        "most importantly by changing the unit of analysis from a country-year to a "
        f"country's path. Iteration 2 then showed decoupling concentrated outside the "
        f"{low_label} tier, an income elasticity of energy of {loglog['slope']:.2f}, "
        "transition archetypes that differ in direction rather than level, and no evidence "
        "that income, growth or fossil production determine how clean a grid is. What we "
        "could not show is why: that would need the mix itself as a predictor, which leaks the "
        "target, or causal data that this file does not contain.\n"
    )

    # ------------------------------------------------------------------ 10
    add("## 10. References\n")
    add(cite.listing() + "\n")

    add("## Team and contributions\n")
    add(
        f"**Team {config.TEAM_NAME}.** The work was split in three parts, as in the project "
        "plan; the brief requires every member to be able to explain every module in the viva."
        "\n"
    )
    add(
        "\n".join(
            f"- **{name} ({roll}).** {detail}"
            for (name, roll, _), detail in zip(config.TEAM, config.CONTRIBUTIONS, strict=True)
        )
        + "\n"
    )
    add(
        "The code, the tests and the first draft of this report were written with AI coding "
        f"agents, mainly {config.AI_TOOL}, and also OpenAI Codex. Members used Gemini and "
        "ChatGPT to understand the statistical methods. Each member's AI disclosure statement "
        "is in Appendix A.\n"
    )

    # ------------------------------------------------------------------ appendices
    add("<!-- pagebreak -->\n")
    add("## Appendix A. AI disclosure statements and reproducibility\n")
    add(
        "The course's AI disclosure statement, one per team member. Sections 1-4 follow the "
        "project record; the tools and the section 5 statement are each student's own.\n"
    )
    add("<!-- small -->\n")
    for (name, roll, _), detail, ai_use in zip(
        config.TEAM, config.CONTRIBUTIONS, config.AI_USE, strict=True
    ):
        add(_disclosure_form(name, roll, detail, ai_use))
    add("<!-- /small -->\n")
    n_placed = len(fig.placed)
    add(
        f"All {len(reg)} figures are files in the `images/` folder; this report prints "
        f"{n_placed} of them, and the other {len(reg) - n_placed} repeat a table or another "
        "figure.\n"
    )
    add(
        "**Reproducibility.** `pip install -r requirements.txt`, then run "
        "`notebooks/A3_workflow.ipynb` top to bottom; it regenerates `data/processed/`, "
        "`images/` and `results/` from the raw CSV with random_state = 42. "
        "`python -m src.report` rebuilds this report. `pytest` covers every transform, guard "
        "and test.\n"
    )
    add("## Appendix B. A1 report\n")
    add(
        "The A1 report (*The World Energy Transition, 1990–2022*, Team Spectrum) is attached "
        "in full as `DAS732_A1_Report.pdf`; in the submitted PDF it follows this page. "
        "As the brief states, it is included for completeness and is not assessed as part of "
        "A3.\n"
    )

    unplaced = sorted(set(reg["filename"]) - set(fig.placed) - set(APPENDIX_ONLY_FIGURES))
    if unplaced:
        add(f"\n<!-- figures registered but not placed: {', '.join(unplaced)} -->\n")
    return "\n".join(s)


def write() -> Path:
    REPORT_DIR.mkdir(exist_ok=True)
    REPORT_MD.write_text(build(), encoding="utf-8")
    return REPORT_MD


if __name__ == "__main__":
    print(write())
