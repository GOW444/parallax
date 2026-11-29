# The Energy Transition, Unrolled: A Two-Iteration Visual Analytics Workflow

**DAS732 Data Visualization · Programming Assignment 3 (A3)**

**Team Spectrum** · International Institute of Information Technology Bangalore · Term 1 2026-27

| Team member | Roll no. | Modules led |
|---|---|---|
| Ravi Abhinav | BT2024239 | Data handling, feedback loop, 2019–21 forecast |
| N Munjikesh | BT2024247 | Statistics, clustering, archetypes, maps |
| Rendla Venkata Pranav | BT2024221 | Supervised models (Random Forests, SHAP), workflow diagram, report, slides, video edit |

Dataset: *World Energy Consumption* (Our World in Data), the only data source. Tools: Python 3.13 and one reproducible notebook (`notebooks/A3_workflow.ipynb`). Date: 29 November 2026.

<!-- pagebreak -->

<!-- toc -->

## Executive summary

**Question.** How are the world's countries moving through the energy transition, and does getting richer still mean using more energy and running a dirtier electricity grid?

**Approach.** We ran the visual analytics process of Keim et al. twice on one dataset (Our World in Data, no supplementary data), using statistics, unsupervised and supervised learning. Iteration 1 analysed a raw 2018 snapshot of 205 countries and exposed four defects of that representation. A feedback loop then changed the unit of analysis from a country in one year to a country's path (4,490 country-year rows became 162 country rows).

**Findings.**

- Energy use per person rises with income across countries (elasticity 1.20, 95% CI 1.13–1.27), yet over time 46 of 162 countries cut it while GDP per person grew, mostly outside the Low income tier.
- Country paths fall into 5 transition archetypes: stable (mean ARI 0.82) but weakly separated (silhouette 0.14), a partition of a continuum.
- Income, growth and fossil production do not predict grid carbon intensity (cross-validated R² 0.02); fossil producers are not significantly dirtier (p = 0.44).
- On 2019–2021, damped Holt had the lowest mean error (2.02 vs 2.47 pp for the naive last value), but three test years show no reliable advantage.

**Limits.** GDP ends in 2018, and all results are associations, not causal effects.

## 1. Introduction and research question

> **How are the world's countries moving through the energy transition, and does getting richer still mean using more energy and running a dirtier electricity grid?**

The question follows on from our A1 visual exploration [1] (Appendix B). A1 found that the global energy mix barely moved: the fossil share of primary energy fell only 5.1 percentage points between 1990 and 2022 (86.9% to 81.8%) while supply grew 76%. It also found that national income predicts how *much* energy a country uses far better than how *clean* it is, and that the electricity grid is the one part of the system visibly in motion. A1 was descriptive: it drew charts of complete-case panels. A3 adds statistical tests, unsupervised and supervised models, and a feedback loop in which what the first iteration learns reshapes the data for a second iteration, following the visual analytics process of Keim et al. [2].

**Table 1.** From the A1 exploration to the questions of A3.

| A1 finding | Question it raised in A3 | Where A3 answers it |
|---|---|---|
| Section A: the global energy mix, 1990–2022 | Does a flat world total hide movement by country? | §5.2 (I1-3), §7.3 (I2-3) |
| Figure 5: linear versus logarithmic axis, same series | Do raw scales mislead statistics and models, and what do logs change? | §5.1 (I1-1), §6, §7.2 (I2-2) |
| Section B: income, renewable share and consumption | Does income still predict how much energy is used, and how clean the grid is? | §7.1–7.2 (I2-1, I2-2), §7.5 (I2-5) |
| Section C: electricity decarbonisation and substitution, 2000–2022 | Which countries are moving, and in which direction? | §5.2 (I1-3), §7.3 (I2-3), §7.6 (I2-6) |

**How to read this report.** Sections 2–4 describe the data, the workflow and the data handling. Section 5 is iteration 1, Section 6 the feedback loop and Section 7 iteration 2; both iterations follow the same pattern (visualize, analyse, draw knowledge). Section 8 answers the research question. Inferences are numbered I1-1 to I1-4 and I2-1 to I2-6; the numbers are labels, not an order. Every analysis is tagged with its type from task 1 of the brief: **[Statistics]** trend, correlation, regression and group tests; **[Unsupervised]** K-means, PCA and Gaussian mixtures; **[Supervised]** Random Forest regression and time-series forecasting.

## 2. Dataset

The only input is OWID's *World Energy Consumption* file [3]. It holds 22,012 rows and 129 columns for 306 entities over the years 1900-2022. 219 of the entities are countries or territories with an ISO code and 87 are aggregates such as regions and income groups. The unit of observation is a country-year. The file describes primary energy by source, electricity generation and its mix, grid carbon intensity, GDP and population.

We keep 37 columns, raw and derived, in six families (Table 2); `results/data_dictionary.csv` lists each one with its description and unit.

**Table 2.** Variable families in the working table (the suffixes `_share_elec` and `_electricity` are left out of the column names).

| Family | n | Columns | Unit |
|---|---|---|---|
| Identity and economy | 6 | country, iso_code, year, population, gdp, gdp_pc | year; people; international-$; international-$ per person |
| Primary energy | 2 | energy_per_capita, energy_per_gdp | kWh per person; kWh per international-$ |
| Electricity generated | 11 | per_capita_electricity, electricity_generation, low_carbon, coal, gas, oil, nuclear, hydro, solar, wind, other_renewable | kWh per person; TWh |
| Electricity mix (% of generation) | 9 | coal, gas, oil, nuclear, hydro, solar, wind, other_renewables, low_carbon | % of generation |
| Emissions and carbon intensity | 3 | greenhouse_gas_emissions, carbon_intensity_elec, ghg_pc | MtCO2e; gCO2 per kWh; tCO2e per person |
| Fossil production per person (to 2016) | 6 | oil_prod_pc_2016, oil_prod_pc_mean_00_16, gas_prod_pc_2016, gas_prod_pc_mean_00_16, coal_prod_pc_2016, coal_prod_pc_mean_00_16 | kWh per person |

Six properties of the file shape every later choice:

- **Aggregates sit beside countries.** 87 of 306 entities are regions, income groups or other aggregates. They are dropped, because otherwise every total would double count.
- **GDP ends in 2018.** Every income-based result stops there.
- **The electricity mix is dense only from 2000, and the last year, 2022, covers about half of the countries.** The analysis window is 2000–2021.
- **Fossil production is listed only for main producers from 2017.** Producer features use 2000–2016 only.
- **Shares are compositional.** The eight electricity shares sum to 100%, so they are not independent numbers (Section 6).
- **Some series are interpolated or modelled by OWID.** We cannot audit them without external data; Qatar's GDP growth, for example, looks implausible and is never used as an example.

Figure 1 shows where the data are missing. The gaps form whole blocks rather than scattered cells: they are structural, which is why filling them would mean extrapolating.

![Figure 1](../images/iter1_missingness_heatmap.png)

**Figure 1.** Percent of the 219 countries and territories missing each core column in each year 2000-2021, marking the 2017 producer-data break and the end of GDP after 2018. *Why this chart:* A column-by-year heatmap shows the structure of missingness (whole blocks versus scattered cells) for every variable at once, which a table of ~400 numbers cannot.

**Supplementary data: none.** No external dataset was joined, for three reasons. A single source has one set of definitions, years and country codes; the whole workflow reruns from one CSV; and the brief asks for supplementary data only 'if any'. Region and income classifications (for example World Bank groups) would have been the obvious additions. Instead, income tiers are derived from the dataset itself as quartiles of each country's mean GDP per person over 2000–02 (Table 3). They are data-derived groups, not official classifications.

**Table 3.** Income tiers (quartiles of mean GDP per person, 2000–02).

| Tier | GDP per person from ($) | to ($) | Countries |
|---|---|---|---|
| Low | 446 | 2,239 | 41 |
| Lower-middle | 2,239 | 6,818 | 40 |
| Upper-middle | 6,818 | 16,804 | 40 |
| High | 16,804 | 56,490 | 41 |

## 3. The visual analytics workflow

Keim et al. [2] describe visual analytics as a loop between data, visualization, models and knowledge (Figure 2a): the generic diamond has two-way edges, lets each stage iterate on itself, and closes with a feedback loop from knowledge back to data. Drawn that way, it hides the order in which things actually happened. Figure 2b therefore *unrolls* our application: every module is one node, coloured by its diamond stage, in the order it ran. Each iteration goes from data to an exploratory visualization and then splits into three lanes, [Statistics], [Unsupervised] and [Supervised]. In each lane a model is followed by a visualization of its output and then by the knowledge drawn from it. Iteration 1's four inferences reach iteration 2's data through a single forward edge labelled *Feedback loop*, which carries the four transformations of Section 6. The unrolled chain has no self-loops and no back-edges.

<!-- pagebreak -->

![Figure 2](../images/workflow.png)

**Figure 2.** (a) The generic Keim et al. diamond, rolled, with its feedback loop back to Data. (b) Our application unrolled: one oval per module in the order it ran, coloured by diamond stage, with three lanes per iteration ([Statistics], [Unsupervised], [Supervised]) and a single forward edge labelled 'Feedback loop' carrying the four inference -> transformation pairs. *Why this chart:* Showing the rolled diamond next to its unrolled form makes the feedback loop explicit: the cycle becomes one labelled forward edge, with no self-loops or back-edges, as the brief asks, and every model is visibly followed by a visualization and a piece of knowledge.

**Table 4.** Modules of the workflow and the rationale for each.

| Module | What it does | Why |
|---|---|---|
| D1 Data | drop aggregates; 2000–2021 window; within-country interpolation; coverage rule | A clean country panel is the precondition for every count, map and model. |
| V1 Visualization | missingness, global mix, distributions, scatter, correlations, map, change | See the data's shape, skew, gaps and geography before modelling it. |
| M1 Models | [Statistics] Mann-Kendall, OLS + Breusch-Pagan; [Unsupervised] K-means + PCA; [Supervised] Random Forest | Baseline models on raw scales, so their failures can be diagnosed. |
| K1 Knowledge | I1-1..I1-4 | Each inference names a defect of the raw representation. |
| Feedback loop | log1p; CLR; trajectories; income tiers + history | Each transformation answers one inference (Section 6). |
| D2 Data | one row per country; log and CLR columns; pre-2019 model table | The unit of analysis becomes a country's path. |
| V2 Visualization | decoupling quadrant, tier box plots, log-log fit, slope chart, archetype heatmap / map / small multiples, forecasts | Views of change, not of a single year. |
| M2 Models | [Statistics] log-log OLS (HC3), Kruskal-Wallis + Holm, Mann-Kendall; [Unsupervised] K-means vs diagonal GMM; [Supervised] RF v2, Holt / ARIMA | Re-model on the new representation with the same validation design. |
| K2 Knowledge | I2-1..I2-6 | Answers to the research question, including negative results. |

All steps run from one notebook with `random_state = 42`, using pandas, scikit-learn [4], statsmodels [5], matplotlib and plotly. Table 5 states, for each question, the analytics method and the visual encoding we chose for it; each figure also carries its own *Why this chart* sentence.

**Table 5.** From question to method to chart.

| Question | Analytics method | Visual encoding | Section |
|---|---|---|---|
| How are the variables distributed and related? | skewness; Pearson and Spearman correlation; OLS with the Breusch–Pagan test [6] | histograms, bubble scatter, paired heatmaps, residual plot | §5.1 |
| Did the low-carbon share move, when and where? | Mann–Kendall trend test [7] with the Hamed–Rao correction [8]; Sen's slope [9]; change and rank change | stacked area, choropleth map, histogram with rank–rank scatter | §5.2 |
| Which countries have alike grids? | K-means [10], PCA, silhouette [11] | PCA scatter with loadings, categorical map | §5.3 |
| Can grid carbon intensity be predicted without leaking the mix? | Random Forest [12] with 5-fold cross-validation; permutation importance | predicted-vs-actual scatter, sorted bars, diverging map | §5.4 |
| Does a transformation fix a defect? | log1p; centred log-ratio [13]; one row per country | before/after pairs of the same view | §6 |
| Does energy decouple from GDP, and does it differ by income tier? | growth difference (CAGR); Kruskal–Wallis [14] with Holm-corrected pairs [15]; log-log OLS with HC3 errors [16] | growth-vs-growth scatter with 45° line, box plot with points, slope chart, log-log fit | §7.1–7.2 |
| What shapes do transition paths take? | K-means against a diagonal Gaussian mixture [17]; stability by adjusted Rand index [18] | model-selection panels, centroid heatmap, map, small multiples | §7.3 |
| Are producers dirtier; do history features help; does a trend beat naive? | Mann–Whitney test [19]; RF v1 against v2 on the same folds, SHAP [20]; Holt [21], ARIMA and naive forecasts [22] with a time split | box plot with points, paired bars, beeswarm, forecast panels | §7.4–7.6 |

## 4. Data handling (beyond A1)

A1 used complete-case panels of 63, 165 and 51 countries and no imputation. A3 keeps every country it defensibly can and documents each step (`results/data_notes.md`). Table 6 shows how the file narrows from the raw rows to the analysis panels.

**Table 6.** From the raw file to the analysis panels.

| Stage | Rows | Countries or entities | Years |
|---|---|---|---|
| Raw file | 22,012 | 306 | 1900-2022 |
| Countries only (ISO code) | 16,512 | 219 | 1900-2022 |
| Window 2000-2021 + core columns | 4,798 | 219 | 2000-2021 |
| After coverage rule (clean panel) | 4,490 | 205 | 2000-2021 |
| Balanced panel (world totals) | 4,422 | 201 | 2000-2021 |
| Snapshot 2018 | 205 | 205 | 2018 |

What each step did to the data:

- 87 entities without an ISO code were dropped (aggregates, plus Kosovo, a real country without an ISO code in this file).
- Analysis window 2000-2021: 2022 covers only about half the countries.
- GDP and energy_per_gdp end in 2018; GDP-based analysis stops there.
- Producer columns list only main producers from 2017; countries producing in 2016 but blank the next year: {'oil': 50, 'gas': 46, 'coal': 31}. Producer features therefore use data up to 2016 only, and the raw producer columns are removed.
- Missing cells in the core columns: 0 internal gaps, so interpolation filled 0 cells. All missingness is structural.
- Mix closure: 153 structural-zero cells filled in 7 countries; 22 rows rescaled to 100 (Chile only).
- Coverage rule dropped 14 countries with >30% missing grid data, leaving 205 countries.
- Balanced panel for world totals: 201 countries.


Three principles sit behind these steps. Nothing is extrapolated: interpolation runs only within a country along time, and the analysis windows handle missingness. Every count is of countries, never aggregates. World totals use a fixed panel so that a country entering the data cannot look like growth.

After these steps the clean panel has 4,490 country-years for 205 countries (A1: at most 165); world totals use a balanced panel of 201 countries. Sanity checks: 0 duplicate country-years, 0 negative cells, mix sums between 99.7% and 100.4%.

<!-- pagebreak -->

## 5. Iteration 1: the raw 2018 snapshot

Iteration 1 deliberately uses the data as it comes: one year (2018, the last year with GDP), raw units and raw percentage shares. Its purpose is to find out what this representation gets wrong.

### 5.1 [Statistics] Levels: how skewed and how related are the variables?

Figure 3 shows how four variables are distributed across countries in 2018, on raw scales. Figure 4 plots GDP against energy use per person. GDP and energy per person are strongly associated (Pearson r = 0.85, Spearman ρ = 0.95, n = 165). The gap between the two coefficients is a first sign that a few extreme countries drive the linear measure, so we fit an ordinary least squares line and read its residuals in Figure 5.

![Figure 3](../images/iter1_distributions.png)

**Figure 3.** Histograms of energy, GDP and electricity per person and grid carbon intensity across countries in 2018, on raw scales, with median and skewness. *Why this chart:* Histograms show the shape of each distribution (skew, long tails, outliers), which decides whether raw scales are suitable for distance-based models and OLS.

![Figure 4](../images/iter1_gdp_vs_energy_linear.png)

**Figure 4.** GDP per person vs primary energy per person in 2018 on linear axes, bubble area = population; top-10 energy users and the 3 most populous countries labelled. *Why this chart:* A scatter is the standard view of a relationship between two quantities; bubble size adds population, so the reader sees that the axes are set by a few small states while most people live in the crowded bottom-left corner.

![Figure 5](../images/iter1_ols_residuals.png)

**Figure 5.** Residuals against fitted values for the raw-scale OLS of energy per person on GDP per person (2018), with a LOWESS trend and the 5 largest residuals labelled. *Why this chart:* The residual-vs-fitted plot is the standard regression diagnostic: a funnel shows heteroscedasticity and a curved trend shows non-linearity, both of which a single R-squared hides.

> **I1-1.** **On raw scales the per-person variables are strongly right-skewed (skewness: Energy per person 2.41, GDP per person 2.38, Electricity per person 4.83).**
>
> - A straight-line OLS of energy on GDP per person is heteroscedastic (Breusch-Pagan p = 0.001, R² = 0.72), and its 4 largest residuals are small-population economies (all under 6 M people): Iceland (0.4 M people), Trinidad and Tobago (1.5 M people), Bahrain (1.5 M people), Singapore (5.8 M people).
> - Only Iceland is below the 1 M small-state cut-off and only Trinidad and Tobago and Bahrain produced fossil fuels in 2016, so these are small, energy-intensive economies rather than the 'small producer states' the plan expected.
> - A handful of such countries dominate distances, fits and axes on raw scales.
>
> **Triggers the feedback loop.**
>
> *Evidence:* iter1_distributions.png, iter1_gdp_vs_energy_linear.png, iter1_ols_residuals.png; results/iter1_skew.json, results/iter1_ols.json, results/iter1_ols_residuals.csv

### 5.2 [Statistics] Change: when and where did the low-carbon share move?

Figure 6 shows world electricity generation by source over 2000-2021, summed over a fixed panel of countries. Figure 7 maps each country's low-carbon share in 2018, and Figure 8 shows how far each country moved between 2000–02 and 2016–18. The global low-carbon share of electricity has no statistically significant monotonic trend over 2000-2021 (Mann–Kendall p = 0.367; Hamed–Rao p = 0.576, which corrects for autocorrelation; Sen's slope +0.09 pp/yr).

![Figure 6](../images/iter1_global_mix_area.png)

**Figure 6.** World electricity generation by source 2000-2021, summed over a fixed panel of countries, with the fossil/low-carbon boundary and the low-carbon share. *Why this chart:* A stacked area shows both the total and each source's contribution over time, so growth in total demand and the shift between sources are visible in one view.

![Figure 7](../images/iter1_lowcarbon_choropleth_2018.png)

**Figure 7.** Share of each country's electricity from nuclear and renewables in 2018, on a fixed 0-100% scale; excluded countries in grey. *Why this chart:* A choropleth shows the spatial pattern of the energy transition (regional clusters such as hydro-rich South America and fossil-based Middle East) that a table or bar chart would hide.

![Figure 8](../images/iter1_change_2000_2018.png)

**Figure 8.** Each country's change in low-carbon electricity share between 2000-02 and 2016-18 (histogram, with the +/- threshold for a large change) and its rank at both endpoints (rank-rank scatter), top movers labelled. *Why this chart:* The histogram shows how large changes are and in which direction; the rank-rank scatter shows whether countries keep their positions (diagonal) or overtake each other, which is exactly what a single-year snapshot cannot show.

> **I1-3.** **Summaries of the low-carbon share of electricity look flat.**
>
> - Between 2000-02 and 2016-18 the median country changed by +0.6 pp (middle half -2.6 to +8.0 pp), and the global share of the balanced panel (35.8% in 2000, lowest 32.0% in 2007, 38.2% in 2021) has no significant monotonic trend (Mann-Kendall tau = 0.14, p = 0.367; Hamed-Rao p = 0.576; Sen's slope +0.09 pp/yr).
> - These summaries hide large moves in opposite directions: 69 of 201 countries (34%) moved by more than 10 pp, 42 up (largest: Sierra Leone 11.2% -> 74.5%, Denmark 16.1% -> 66.3%, Falkland Islands 0.0% -> 50.0%, Cambodia 7.0% -> 53.3%) and 27 down (largest: Congo 100.0% -> 41.2%, Rwanda 100.0% -> 45.6%, Tanzania 95.5% -> 43.0%, Ghana 82.4% -> 45.1%).
> - The ranking is broadly kept (Spearman rho = 0.91), yet the median country moved 15 places.
> - The plan's 'large change' therefore holds for 34% of countries, not for the typical one: a 2018 snapshot cannot tell a country that rose to its level from one that fell to it or stayed there.
>
> **Triggers the feedback loop.**
>
> *Evidence:* iter1_change_2000_2018.png, iter1_global_mix_area.png, iter1_lowcarbon_choropleth_2018.png; results/iter1_change_summary.json, results/iter1_change.csv, results/iter1_mk_global.json, results/global_lowcarbon_share.csv

### 5.3 [Unsupervised] K-means and PCA on raw shares

We ran K-means on the 8 standardised mix shares and 3 intensities (n = 205 countries). A rule fixed before fitting chose k: highest silhouette among the k whose every cluster has >= 5 countries (ties -> smaller k). This gives k = 8 and a mean silhouette of 0.36, which Kaufman and Rousseeuw [23] call weak structure. The clusters largely re-label each country's dominant source (adjusted Rand index ARI = 0.66). Figure 9 projects the countries onto two principal components and Figure 10 maps the clusters.

![Figure 9](../images/iter1_kmeans_pca.png)

**Figure 9.** Countries on the first two principal components of the iteration 1 clustering features, coloured by K-means cluster, next to a correlation circle of the feature loadings. *Why this chart:* A PCA biplot is the usual way to see 11-dimensional clusters in 2-D and to read which features separate them; splitting points and arrows into two panels with the same axes keeps both readable.

![Figure 10](../images/iter1_kmeans_map.png)

**Figure 10.** Each country's iteration 1 K-means cluster (k = 8) on a world map. *Why this chart:* A categorical choropleth shows whether clusters follow geography (regional resource endowments) or cut across it, which a scatter plot cannot show.

> **I1-2.** **Euclidean K-means on the raw shares and intensities gives k = 8 (the largest k tried; silhouette has no clear peak) with a mean silhouette of 0.36, which is 'weak' structure (Kaufman & Rousseeuw). 7 of 8 clusters are named after one source, and the clusters largely re-label each country's dominant source (ARI = 0.66).**
>
> - The shares are a composition: every row sums to 100 (within ±0.004), the 8 shares have rank 7 (one dimension is redundant) and 64% of their pairwise correlations are negative, partly forced by the fixed sum.
> - The smallest cluster (C8, high Solar share, n = 8: Cook Islands; Honduras; Namibia; Palestine; Samoa; Tonga; Vanuatu; Yemen) is split off by a share with a small spread (sd 4.1 pp, centre 17.3%), although 88% of its grids are mostly Oil: z-scoring inflates small absolute differences in minor sources.
> - Cluster C6 (high Energy per person, n = 10) is defined by scale, not by the mix: it puts Iceland (28 gCO2/kWh) with Brunei (500 gCO2/kWh).
> - PC1 (23% of variance) is driven by Oil share, Carbon intensity, Hydro share.
> - Raw shares in Euclidean space therefore group countries by their largest source and by scale, not by how their mix is changing.
>
> **Triggers the feedback loop.**
>
> *Evidence:* iter1_kmeans_k_selection.png, iter1_kmeans_pca.png, iter1_kmeans_map.png; results/iter1_kmeans.json, results/iter1_clusters.csv, results/iter1_composition_checks.json, results/iter1_pca.json

### 5.4 [Supervised] Random Forest for grid carbon intensity

A Random Forest [12] (500 trees, 5-fold cross-validation, n = 165) predicts 2018 grid carbon intensity from income, energy use, population and 2016 fossil production. **Leakage guard:** carbon intensity is computed from the electricity mix, so no mix share, mix-derived or emissions column may be a feature; `models.assert_no_leakage` checks every feature name before each fit. Result: R² 0.02 ± 0.10 and MAE 167 gCO2/kWh, against 177 for a mean predictor. Figure 11 compares predictions with actual values and Figure 12 maps the errors.

![Figure 11](../images/iter1_rf_pred_vs_actual.png)

**Figure 11.** Out-of-fold Random Forest predictions of 2018 grid carbon intensity against the actual values, with the 1:1 line, the mean-predictor baseline, cross-validated metrics and the 8 largest errors named; colour = dominant source (display only). *Why this chart:* A predicted-vs-actual scatter shows both overall fit (distance from the 1:1 line) and which countries fail; colouring by a variable the model never saw reveals systematic error that one R-squared value hides.

![Figure 12](../images/iter1_rf_residual_map.png)

**Figure 12.** Out-of-fold Random Forest residual (actual minus predicted carbon intensity, 2018) for each of the countries in the RF set, on a diverging scale centred at 0. *Why this chart:* A diverging choropleth centred at zero shows whether errors cluster in space (e.g. hydro-rich regions under one colour), which a residual table cannot show.

> **I1-4.** **The iteration 1 Random Forest barely beats a mean predictor: cross-validated R² = 0.02 ± 0.10 (baseline -0.01), MAE = 167 vs 177 gCO2/kWh for the baseline.**
>
> - Its errors are systematic by the dominant source, which it is not allowed to see: median residual (actual - predicted, gCO2/kWh) Hydro -205, Nuclear -159, Gas +59, Oil +151, Coal +185 (Kruskal-Wallis p < 0.001, significant): hydro- and nuclear-dominated grids are predicted too dirty and gas-, oil- and coal-dominated grids too clean.
> - The errors do not concentrate by income or size: median absolute error by 2018 GDP quartile Q2 126, Q3 133, Q4 (richest) 149, Q1 (poorest) 184 (p = 0.379, not significant), and small state 123, other 146 (p = 0.633, not significant).
> - Largest errors: Lesotho (Hydro, -536), Hong Kong (Coal, +494), Botswana (Coal, +466), Lebanon (Oil, +446), Puerto Rico (Oil, +429).
> - Only Population, Gas production per person (2016) and Coal production per person (2016) have a mean rise in held-out MAE, when shuffled, larger than its sd, and the largest rise (12 gCO2/kWh) is small next to the MAE; GDP per person and Oil production per person (2016) add nothing on average.
> - Single-year income, energy-use and producer features carry little information about how a grid is built; iteration 2 tests whether history and context add any.
>
> **Triggers the feedback loop.**
>
> *Evidence:* iter1_rf_pred_vs_actual.png, iter1_rf_importance.png, iter1_rf_residual_map.png; results/iter1_rf_metrics.json, results/iter1_rf_errors.csv, results/iter1_rf_error_groups.json, results/iter1_rf_importance.csv

### 5.5 What iteration 1 taught us

The raw snapshot misleads in four ways. Its scales are skewed (I1-1), its percentage shares are treated as independent numbers (I1-2), a single year hides change (I1-3) and a model without history or context learns little (I1-4). Section 6 answers each with one transformation.

## 6. The feedback loop: from inferences to a transformed dataset

Each iteration 1 inference names a defect, and each defect gets one transformation (Table 7). Together they change the scale of the variables, the geometry of the mix and, most importantly, the unit of analysis.

**Table 7.** Inference → transformation.

| Inference | Transformation | What changes | Before/after figure |
|---|---|---|---|
| I1-1 | log1p of the skewed variables; small-state flag (never dropped) | scale | loop_skew_before_after.png |
| I1-2 | centred log-ratio (CLR) of the 8 mix shares, eps sensitivity | geometry of the mix (percentages -> log-ratios) | loop_clr_before_after.png |
| I1-3 | country-year panel reshaped into one row per country (trajectories) | unit of analysis | loop_before_after_table.png |
| I1-4 | income tiers from 2000-02 GDP; growth, decoupling, producer history | new context features (no mix-derived feature) | loop_before_after_table.png |


**Why this is a substantial transformation.** The unit of analysis changes from *a country in one year (2018 snapshot)* to *a country's path, 2000-2018 (one row per country)*: 4,490 country-year rows become 162 country rows, and 16 snapshot features become 26 columns, most built from several years. The largest absolute skewness falls from 4.83 to 0.75. The mix changes from 8 shares in % (each row sums to 100) to 8 CLR log-ratios (each row sums to 0).


**CLR and its ε.** Shares that sum to 100% are compositional: their correlations are partly forced by the constant sum, and Euclidean distances on raw percentages overweight the large sources [13]. The centred log-ratio clr(x) = log(x + ε) − mean(log(x + ε)) compares ratios between sources. ε = 0.1 pp handles zero shares; the result is not sensitive to it (ε = 0.01: silhouette 0.29, ARI 0.67, ε = 1: silhouette 0.28, ARI 0.68; silhouette at the default 0.27).


**Two trajectory tables.** A descriptive table uses endpoints up to 2019–21 for visuals; a model table uses no year after 2018, and its builder raises an error if given later data, so the Random Forest v2 and the 2019–21 forecast cannot see the future.

Table 13 lists what changed; Figure 13 shows the effect of log1p on skew (Table 8) and Figure 14 shows the effect of the CLR on the geometry of the mix.

![Figure 13](../images/loop_skew_before_after.png)

**Figure 13.** Histograms of energy, electricity and GDP per person in 2018, raw (top) and after log1p (bottom), with n and skewness from results/loop_skew.csv. *Why this chart:* Paired histograms on the same countries show the shape change directly: a long right tail on the raw scale becomes a roughly symmetric distribution after log1p.

![Figure 14](../images/loop_clr_before_after.png)

**Figure 14.** PCA of the 2018 electricity mix for the iteration 2 countries: z-scored raw shares (left) vs CLR log-ratios (right), coloured by dominant source, with the pair whose distance rank rises most joined in both panels. *Why this chart:* Side-by-side PCA scatters of the same countries show how the representation changes the geometry: which countries are neighbours, and how much variance the first two components hold.

**Table 8.** Skewness before and after log1p (2018).

| Variable | n | Skew (raw) | Skew (log1p) |
|---|---|---|---|
| energy_per_capita | 205 | 2.414 | -0.562 |
| per_capita_electricity | 205 | 4.832 | -0.753 |
| gdp_pc | 165 | 2.381 | -0.378 |
| energy_per_gdp | 165 | 2.215 | 0.719 |
| ghg_pc | 205 | 1.778 | 0.689 |

Iteration 2 tests six hypotheses taken from our plan, which was written before the analysis. Each one opens its subsection in Section 7, and Section 8 reports which ones the data did not support.

<!-- pagebreak -->

## 7. Iteration 2: trajectories, archetypes and re-modelling

Iteration 2 starts from the transformed data: 162 countries, one row each, in the four income tiers of Table 3. All results are associations between countries or over time.

### 7.1 [Statistics] Decoupling of energy from GDP, by income tier

*Hypothesis (from the plan):* Energy use is decoupling from GDP, and more so in richer income tiers.

Decoupling = growth of GDP per person minus growth of energy per person (CAGR, 2000–02 to 2016–18). *Absolute* decoupling means GDP rose while energy per person fell; *relative* means both rose but energy more slowly. Differences between income tiers use the Kruskal–Wallis test [14] with Holm-corrected pairwise comparisons [15]. Figure 15 classifies every country, Figure 16 compares the tiers and Figure 17 shows the low-carbon share of each tier at both ends of the window.

![Figure 15](../images/iter2_decoupling_quadrant.png)

**Figure 15.** Each country's yearly growth of GDP per person vs energy use per person (2000-02 to 2016-18), with the 45-degree and zero lines, the decoupling classes and their counts; colour = data-derived income tier, hollow = small state. *Why this chart:* A growth-vs-growth scatter turns decoupling into geometry: the 45-degree line separates relative decoupling from coupling and the zero line marks absolute decoupling, so the class of every country is visible at once.

![Figure 16](../images/iter2_decoupling_by_tier.png)

**Figure 16.** Decoupling (GDP growth minus energy growth, pp per year) per income tier: box plot plus every country, n per tier, the Kruskal-Wallis p and the Holm-corrected pairs that differ. *Why this chart:* A box plot with the points overlaid shows each tier's median and spread and every country behind it, which matters with ~40 countries per tier; the test results sit on the same figure.

![Figure 17](../images/iter2_slope_lowcarbon_by_income.png)

**Figure 17.** (a) Median low-carbon share of electricity per income tier in 2000-02 and 2019-21, with the middle 50% of countries as a bar at each end; (b) the median of each country's own change, per tier. *Why this chart:* A slope chart compares four groups at two time points with one line each, and the separate bar panel shows the per-country median change directly, because it need not equal the difference of the two tier medians.

> **I2-1.** **Energy use is decoupling from GDP, but mainly outside the poorest tier.**
>
> - Of 162 countries, 46 decoupled absolutely (GDP per person up, energy per person down) and 75 relatively; 29 of 41 High-tier countries decoupled absolutely, while the Low tier is mostly coupled (17 of 41).
> - Decoupling differs by tier (Kruskal-Wallis p < 0.001), but only because the Low tier differs from each other tier (Holm p = 0.004, = 0.001, < 0.001); the other three tiers do not differ from each other (Holm p >= 1.00).
> - The High tier's median low-carbon share rose 22% -> 39% (median change +8.4 pp) while the Low tier's median change is +0.0 pp.
> - Tiers come from 2000-02 GDP, so regression to the mean inflates measured growth in the lowest tier; the comparison is descriptive, not causal.
>
> *Evidence:* iter2_decoupling_quadrant.png, iter2_decoupling_by_tier.png, iter2_slope_lowcarbon_by_income.png; results/iter2_decoupling_counts.csv, results/iter2_kw.json, results/iter2_pairwise.csv, results/iter2_tier_lowcarbon.csv

### 7.2 [Statistics] Income elasticity of energy on log scales

*Hypothesis (from the plan):* Logs help OLS: a log-log fit explains more and is less heteroscedastic.

We regress log energy per person on log GDP per person with heteroscedasticity-robust HC3 standard errors [16]; the slope is an elasticity. Figure 18 shows the fit.

![Figure 18](../images/iter2_loglog_gdp_energy.png)

**Figure 18.** Energy vs GDP per person (2018) on log-log axes with the OLS fit, its HC3 95% confidence band, the elasticity with CI, R-squared and Breusch-Pagan p; the largest residuals are named. *Why this chart:* Log axes turn a multiplicative relationship into a straight line whose slope is the elasticity, and spread the countries that crowded the corner of the raw-scale plot.

> **I2-2.** **On log-log axes energy per person rises more than proportionally with GDP per person across countries: elasticity 1.20 (95% CI 1.13-1.27, HC3, n = 165), so a country with 10% higher GDP per person uses about 12% more energy per person.**
>
> - The log model explains more (R² 0.72 -> 0.90) and is less heteroscedastic (Breusch-Pagan p = 0.001 -> = 0.040), but not fully homoscedastic.
> - This cross-sectional elasticity > 1 coexists with absolute decoupling over time in rich countries (I2-1): the cross-section compares countries, the trajectory follows each country, and neither is a causal effect of income.
>
> *Evidence:* iter2_loglog_gdp_energy.png, iter1_gdp_vs_energy_linear.png; results/iter2_loglog.json, results/iter2_ols_comparison.csv

### 7.3 [Unsupervised] Transition archetypes

*Hypothesis (from the plan):* Trajectory + CLR clusters are better separated than the iteration 1 clusters and read as transition archetypes such as 'Legacy clean (hydro/nuclear)' and 'Fast wind/solar adopters'.

Countries are clustered on 17 standardised features: 9 trajectory features (growth, decoupling, change in the low-carbon, coal and solar+wind shares, carbon-intensity change, slope) and the 8 CLR mix coordinates. Small states (< 1 M people) are left out of the fit and assigned to the nearest centroid afterwards. K-means [10] and a diagonal-covariance Gaussian mixture [17] are compared for k = 3..7 by a rule fixed in advance (highest silhouette among the k (and methods) whose every cluster has >= 5 countries; GMM is used only if its BIC-best k also meets the size rule and its silhouette beats K-means (ties -> K-means, smaller k)); K-means with k = 5 is chosen. Archetype names follow a rule too: the source with the largest positive CLR centroid, plus the direction of the archetype's Mann–Kendall trend (Table 9). The source word names the source that is most over-represented relative to the average country, not necessarily the largest share in every member: a 'Gas grids' country can still generate mostly from coal. Figure 19 shows the model selection. Figure 20 profiles each archetype, Figure 21 maps them and Figure 22 shows each group's path.

**Table 9.** The archetypes. Counts include small states assigned after the fit; the profile heatmap counts only the countries in the fit. Names follow the CLR rule above (most over-represented source), not each member's largest source.

| Archetype | Name (rule-based) | Countries | Sen slope (pp/yr) | Largest members |
|---|---|---|---|---|
| A1 | Gas grids, low-carbon share flat | 45 | +0.03 | India, Indonesia, Pakistan, Nigeria |
| A2 | Hydro grids, low-carbon share flat | 43 | +0.14 | Brazil, Ethiopia, Democratic Republic of Congo, Turkey |
| A3 | Oil grids, low-carbon share rising | 30 | +0.62 | Yemen, Niger, Syria, Cambodia |
| A4 | Coal grids, low-carbon share rising | 25 | +1.37 | China, United States, Germany, United Kingdom |
| A5 | Hydro grids, low-carbon share falling | 19 | -1.36 | Vietnam, Tanzania, Peru, Ghana |

![Figure 19](../images/iter2_k_selection.png)

**Figure 19.** K-means inertia and silhouette and diagonal-GMM BIC and silhouette for k = 3..7 on the archetype matrix; the silhouette panels use the same 0-0.5 scale and quality bands as the iteration 1 figure, and a circle would mark any k with a cluster under 5 countries (none). *Why this chart:* Small multiples put the four model-selection criteria on one k axis, so the choice follows the documented rule rather than one favourite curve; a shared silhouette scale keeps small differences from looking like swings.

![Figure 20](../images/iter2_archetype_profiles.png)

**Figure 20.** Standardised centroid of every archetype on the 9 trajectory and 8 CLR features. *Why this chart:* A diverging heatmap centred at 0 shows at a glance which features separate which archetype, and the black line splits trajectory features from mix features.

![Figure 21](../images/iter2_archetype_map.png)

**Figure 21.** Archetype of every country in the iteration 2 set (small states assigned post hoc). *Why this chart:* A categorical choropleth checks whether the archetypes are geographic blocs or cut across regions, which the heatmap cannot show.

![Figure 22](../images/iter2_archetype_small_multiples.png)

**Figure 22.** Median and interquartile band of the low-carbon share of electricity, 2000-2021, per archetype. *Why this chart:* One panel per archetype on a shared y axis shows each group's path without the overplotting of 160 lines, and makes levels directly comparable.

> **I2-3.** **K-means on trajectory + CLR features gives 5 archetypes.**
>
> - A1 Gas grids, low-carbon share flat (n = 45, Sen slope +0.03 pp/yr, e.g. India, Indonesia, Pakistan, Nigeria).
> - A2 Hydro grids, low-carbon share flat (n = 43, Sen slope +0.14 pp/yr, e.g. Brazil, Ethiopia, Democratic Republic of Congo, Turkey).
> - A3 Oil grids, low-carbon share rising (n = 30, Sen slope +0.62 pp/yr, e.g. Yemen, Niger, Syria, Cambodia).
> - A4 Coal grids, low-carbon share rising (n = 25, Sen slope +1.37 pp/yr, e.g. China, United States, Germany, United Kingdom).
> - A5 Hydro grids, low-carbon share falling (n = 19, Sen slope -1.36 pp/yr, e.g. Vietnam, Tanzania, Peru, Ghana).
> - A4 (Coal grids, low-carbon share rising) is decarbonising fastest (+1.37 pp/yr, Hamed-Rao p < 0.001) and A5 (Hydro grids, low-carbon share falling) is moving backwards (-1.36 pp/yr).
> - The partition is reproducible (ARI across 20 seeds: mean 0.82, min 0.74) but not well separated: silhouette 0.14 ('no substantial' structure), lower than K-means on the iteration 1 raw features for the same countries (0.33 at k = 8, 0.28 at k = 5).
> - Iteration 1 clusters were tighter because they re-labelled the dominant source; the archetypes trade that compactness for groups that differ in the direction of change.
> - They are a useful partition of a continuum, not natural types.
>
> *Evidence:* iter2_k_selection.png, iter2_vs_iter1_silhouette.png, iter2_archetype_profiles.png, iter2_archetype_map.png, iter2_archetype_small_multiples.png; results/iter2_stability.json, results/archetype_names.csv, results/iter2_mk_archetypes.csv, results/iter2_silhouette_compare.json

### 7.4 [Statistics] Are fossil producers stuck with dirty grids?

*Hypothesis (from the plan):* Fossil producers are stuck with carbon-intensive grids.

We compare the 2018 grid carbon intensity of fossil producers with all other countries using the Mann–Whitney test [19] and the rank-biserial correlation as effect size. Figure 23 shows both groups.

![Figure 23](../images/iter2_producers_carbon.png)

**Figure 23.** Grid carbon intensity in 2018 for fossil producers (production >= own energy use, 2000-16 means) and all other countries, with the Mann-Whitney test. *Why this chart:* A box plot with every country overlaid compares two groups' medians and spreads and shows the exceptions (clean-grid producers) that a bar of means would hide.

> **I2-4.** **Fossil producers (fossil production per person >= own energy use, 2000-16; n = 45) and the other 160 countries: median 2018 grid carbon intensity 490 vs 443 gCO2/kWh (Mann-Whitney p = 0.438, rank-biserial r = -0.08).**
>
> - The cleanest producers are Norway (35), Canada (133), Angola (159) gCO2/kWh.
> - The plan's hypothesis that producers are 'stuck' with carbon-intensive grids is not supported: the medians differ by little, the effect size is negligible and the test is not significant.
> - Both groups span almost the whole range, so what a country digs up says little about how it makes electricity.
> - Association only; no causal claim.
>
> *Evidence:* iter2_producers_carbon.png; results/iter2_producers.json

### 7.5 [Supervised] Random Forest v2

*Hypothesis (from the plan):* Adding leak-free history features improves the Random Forest; if not, report that.

RF v2 adds the history and context features asked for by I1-4 to the iteration 1 features and is scored on the same 162 countries and the same folds as a re-scored v1 (3 iteration 1 countries lack trajectory data). The leakage guard is re-run on the new features. A log transform would not change a Random Forest (trees split on ranks), so any change comes from the new features, not from rescaling. Importance is read two ways: held-out permutation importance and SHAP values [20] from a forest refitted on all rows (for explanation only). Figure 24 compares the models and Figure 25 shows the direction of each feature's effect.

![Figure 24](../images/iter2_rf_improvement.png)

**Figure 24.** Cross-validated R² and MAE of the mean predictor, RF v1 and RF v2 on the same countries and folds (bars = mean, whiskers = fold sd, lines = paired folds). *Why this chart:* Bars with fold error bars show the size of the change against fold-to-fold noise, and the paired lines show whether v2 wins consistently or only on average.

![Figure 25](../images/iter2_shap_summary.png)

**Figure 25.** SHAP beeswarm for RF v2: one dot per country and feature; position = how much that feature pushed the prediction, colour = the feature's value (red high, blue low). *Why this chart:* A beeswarm shows both how much a feature matters and in which direction its high and low values push the prediction, which a bar of mean importance cannot show.

> **I2-5.** **Effect of adding the feedback loop's history and context features to the Random Forest: on the same 162 countries and folds, mean R² goes 0.02 -> 0.03 and MAE 166 -> 171 gCO2/kWh (mean predictor 178); v2 has the lower MAE in 1 of 5 folds (mean paired change +4.4 +- 7.3), so the change is within fold-to-fold noise.**
>
> - Added features whose held-out importance exceeds its sd: Coal production history.
> - Of the 15 countries v1 got most wrong, v2 reduced the error for 11.
> - SHAP puts the largest mean |contribution| (gCO2/kWh) on Population (34), Energy intensity (2018) (16), Energy growth 2001-17 (15).
> - The I1-4 diagnosis stands: what sets a grid's carbon intensity is its mix (hydro, nuclear, coal), which is banned as a feature to avoid leakage; income, growth and fuel production are weak proxies for it.
>
> *Evidence:* iter2_rf_improvement.png, iter2_rf_importance.png, iter2_shap_summary.png; results/iter2_rf_metrics.json, results/rf_comparison.csv, results/iter2_rf_comparison.json, results/iter2_rf_error_change.csv, results/iter2_shap_values.csv

### 7.6 [Supervised] Forecast vs reality, 2019–2021

*Hypothesis (from the plan):* Trend-based group forecasts beat the naive last value, and 2020 shows a COVID demand shock.

The same clustering is re-fitted on the pre-2019 table, and each group's median low-carbon share is forecast from 2000–2018 only (time-based split; the code asserts that training ends in 2018 and the test years are exactly 2019–2021). Holt's linear trend [21] (plain and damped) and ARIMA(1,1,0) are compared with the naive last value [22] (Table 10, Figure 26).

**Table 10.** Forecast MAE (pp), 2019–2021.

| Group | ARIMA(1,1,0) | Holt | Holt damped | Naive |
|---|---|---|---|---|
| P1: Gas grids | 1.28 | 1.14 | 1.19 | 1.2 |
| P2: Hydro grids | 1.21 | 1.1 | 1.47 | 1.29 |
| P3: Coal grids | 3.45 | 3.27 | 3.66 | 5.7 |
| P4: Oil grids | 3.32 | 2.66 | 2.73 | 2.98 |
| P5: Hydro grids | 1.21 | 5.0 | 1.07 | 1.16 |

![Figure 26](../images/iter2_forecast_vs_actual.png)

**Figure 26.** Median low-carbon share per pre-2019 group: training years 2000-2018, the four methods' 2019-2021 forecasts, the ARIMA 95% interval and the actual values; top row on the full scale, bottom row zoomed on 2015-2021 with its own y scale. *Why this chart:* Small multiples with the training history, forecasts and actual points on one time axis show at a glance whether any method beat the naive last value, and the zoom row separates methods that overlap on the full scale.

> **I2-6.** **Trained on 2000-2018 and tested on 2019-2021, the 5 pre-2019 groups (same method and k as the archetypes; ARI with them 0.79) give mean MAE: Naive (last value) 2.47 pp, Holt linear trend 2.63 pp, Holt damped trend 2.02 pp, ARIMA(1,1,0) 2.09 pp.**
>
> - Against the naive last value (2.47 pp), Holt wins in 4 of 5 groups, damped Holt in 4 and ARIMA(1,1,0) in 2.
> - Electricity generation of the balanced panel changed -0.3% in 2020 (vs +1.3% in 2019); 65% of the 2020 forecast errors are positive (actual share above the forecast), consistent with fossil generation falling more than low-carbon generation when demand dropped, though three test years cannot separate a COVID effect from trend.
> - Group medians are smooth, so errors are small in pp; this says nothing about forecasting single countries.
>
> *Evidence:* iter2_forecast_vs_actual.png; results/iter2_forecast_metrics.csv, results/iter2_covid.json, results/iter2_pre2019_groups.json, results/iter2_group_series.csv

## 8. Discussion

### 8.1 Answer to the research question

*Does getting richer still mean using more energy?* Across countries, yes: energy per person rises slightly more than proportionally with GDP per person (elasticity 1.20, I2-2). Over time, not necessarily: 46 of 162 countries cut energy per person while growing (I2-1). The two statements are about different comparisons and are not in conflict.

*Does it mean a dirtier grid?* No clear link. The Random Forest could not predict grid carbon intensity from income, growth or fuel production even after the feedback loop (I1-4, I2-5), and fossil producers are not significantly dirtier (I2-4, p = 0.44). What sets a grid's carbon intensity is its mix, which reflects resources and policy choices that income does not capture.

*How are countries moving?* Along a few broad paths (I2-3): the coal-enriched archetype (it includes China, the United States and Germany, whose largest sources differ) gained low-carbon share fastest; one hydro-enriched archetype lost share, and about half of its members generate mostly from oil, so this dataset cannot say why; the gas- and hydro-enriched rest were mostly flat. The flat global trend in iteration 1 (I1-3) hides these opposing movements, which is what the feedback loop was built to reveal.

### 8.2 The ten inferences

Table 11 lists every inference with its key number, the figures that support it and whether it triggered the feedback loop.

**Table 11.** Inference register.

| ID | Finding | Key number | Type | Figures | Triggers loop |
|---|---|---|---|---|---|
| I1-1 | Raw per-person variables are skewed, and a straight-line fit is heteroscedastic | max skewness 4.83; Breusch–Pagan p = 0.001 | Statistics | 3–5, 13 | yes |
| I1-2 | K-means on raw shares re-labels each grid's dominant source | silhouette 0.36; ARI 0.66 | Unsupervised | 9–10, 14 | yes |
| I1-3 | A flat world total hides large moves in opposite directions | 69 of 201 countries moved more than 10 pp | Statistics | 6–8 | yes |
| I1-4 | Income, energy and producer features barely beat a mean predictor | R² 0.02 ± 0.10 | Supervised | 11–12 | yes |
| I2-1 | Energy decouples from GDP, mostly outside the Low tier | 46 absolute and 75 relative of 162; Kruskal–Wallis p = 8.3e-05 | Statistics | 15–17 | no |
| I2-2 | Across countries, energy rises slightly faster than income | elasticity 1.20 (95% CI 1.13–1.27) | Statistics | 18 | no |
| I2-3 | 5 transition archetypes, stable but weakly separated | ARI 0.82; silhouette 0.14 (iteration 1: 0.28) | Unsupervised | 19–22 | no |
| I2-4 | Fossil producers are not significantly dirtier | 490 vs 443 gCO2/kWh; p = 0.44 | Statistics | 23 | no |
| I2-5 | History features do not improve the Random Forest | v2 better in 1 of 5 folds; MAE v2 171, v1 166 gCO2/kWh | Supervised | 24–25 | no |
| I2-6 | Damped Holt has the lowest mean error, but no method beats the naive last value reliably over three test years | mean MAE 2.02 vs naive 2.47 pp; groups beaten: linear Holt in 4, damped Holt in 4, ARIMA(1,1,0) in 2 of 5; generation in 2020 -0.3% | Supervised | 26 | no |

### 8.3 Hypotheses the data did not support

Several claims in our plan were guesses until the data answered them. Table 12 lists every one that the data did not support; reporting them is part of testing a hypothesis.

**Table 12.** Plan hypotheses the data did not support.

| Inference | Plan claim | What the data showed |
|---|---|---|
| I1-1 | The dominating countries are small states | 1 of 4 (Iceland) |
| I1-1 | The dominating countries are fossil producers | 2 of 4 (Trinidad and Tobago, Bahrain) |
| I1-2 | Clusters are driven by scale | 1 of 8 clusters |
| I1-2 | There is a tiny cluster of high-consumption small states | smallest = 'high Solar share' (n = 8), 4 of 8 small states |
| I1-3 | The typical country's low-carbon share changed a lot | median +0.6 pp |
| I1-4 | The Random Forest reaches a moderate R-squared | R-squared 0.02 +/- 0.10 |
| I1-4 | Small states have bigger errors | small state 123 vs other 146 gCO2/kWh; p = 0.633 |
| I2-1 | Each richer tier decouples more than the one below it | 1 of 3 adjacent pairs differ |
| I2-2 | The log-log fit is homoscedastic | p = 0.040 |
| I2-3 | The iteration 2 clusters are better separated than iteration 1's | 0.28 (iteration 1) vs 0.14 (iteration 2) |
| I2-4 | Fossil producers have dirtier grids | median 490 vs 443 gCO2/kWh, p = 0.44 |
| I2-5 | The history features improve the Random Forest | better in 1 of 5, mean change +4.4 gCO2/kWh |
| I2-6 | Holt linear trend beats the naive last value | 2.63 vs 2.47 pp |

### 8.4 What the feedback loop changed

The loop changed the questions the models could answer more than their scores. Clustering trajectories produced groups that differ in direction of change, at the cost of a lower silhouette than the dominant-source clusters of iteration 1; the supervised model did not improve. Both are reported as found: a feedback loop is a test of a hypothesis about the data, and some of ours were rejected (Table 13).

**Table 13.** Iteration 1 against iteration 2.

| Aspect | Iteration 1 | Iteration 2 |
|---|---|---|
| Unit of analysis | a country in one year (2018 snapshot) | a country's path, 2000-2018 (one row per country) |
| Rows | 4,490 country-years (205 in the snapshot) | 162 countries |
| Feature columns | 16 | 26 |
| Largest absolute skewness | 4.83 | 0.75 |
| Mix representation | 8 shares in % (each row sums to 100) | 8 CLR log-ratios (each row sums to 0) |
| K-means silhouette, same countries, k = 5 | 0.28 | 0.14 |
| Random Forest MAE (gCO2/kWh, same folds) | 166 (mean predictor 178) | 171 |
| What became visible | levels in one year, by dominant source | direction and speed of change, by income tier and archetype |

### 8.5 Limitations

**Data**

- GDP ends in 2018, so every income-based result stops there; 164 of 205 countries have the GDP endpoints needed and 162 are in the iteration 2 set.
- OWID's own series contain interpolated and modelled values; we cannot audit them without external data.
- Producer data break after 2016; producer features use 2000–2016 only.

**Method**

- CLR needs a pseudo-count ε for zero shares; results were checked for ε = 0.01, 0.1 and 1 (Section 6).
- Income tiers are data-derived quartiles, not official classifications; tiers set from 2000–02 GDP and growth measured from the same baseline invite regression to the mean.
- With 162–205 countries the tests have limited power, and 5 cross-validation folds are too few to test the Random Forest difference formally.
- The forecast has three test years and forecasts group medians, not single countries.

**Inference**

- All results are associations between countries or over time; none is causal.
- Country-level patterns say nothing about households or regions inside a country.
- Space enters only through maps and the small-state flag: no test of spatial dependence was run, so neighbouring countries are treated as independent and no regional claim is made beyond what the maps show.
- The archetypes partition a continuum (silhouette 0.14); they are descriptive labels, not natural types.

## 9. Conclusion

Iteration 1 showed that a raw 2018 snapshot misleads in four ways: skewed scales, percentage shares treated as independent numbers, a single year that hides change, and a model without context. The feedback loop answered each with a transformation, most importantly by changing the unit of analysis from a country-year to a country's path. Iteration 2 then showed decoupling concentrated outside the Low tier, an income elasticity of energy of 1.20, transition archetypes that differ in direction rather than level, and no evidence that income, growth or fossil production determine how clean a grid is. What we could not show is why: that would need the mix itself as a predictor, which leaks the target, or causal data that this file does not contain.

## 10. References

[1] DAS732 A1 report, Team Spectrum (2026). *The World Energy Transition, 1990–2022* (Appendix B).
[2] D. Keim, G. Andrienko, J.-D. Fekete, C. Görg, J. Kohlhammer and G. Melançon (2008). Visual Analytics: Definition, Process, and Challenges. In *Information Visualization: Human-Centered Issues and Perspectives*, LNCS 4950, Springer, pp. 154–175. doi:10.1007/978-3-540-70956-5_7
[3] Our World in Data. World Energy Consumption dataset (energy-data). https://github.com/owid/energy-data, distributed via Kaggle: https://www.kaggle.com/datasets/pralabhpoudel/world-energy-consumption
[4] F. Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research* 12: 2825–2830.
[5] S. Seabold and J. Perktold (2010). statsmodels: Econometric and statistical modeling with Python. *Proceedings of the 9th Python in Science Conference*.
[6] T. S. Breusch and A. R. Pagan (1979). A simple test for heteroscedasticity and random coefficient variation. *Econometrica* 47(5): 1287–1294.
[7] H. B. Mann (1945). Nonparametric tests against trend. *Econometrica* 13(3): 245–259.
[8] K. H. Hamed and A. R. Rao (1998). A modified Mann-Kendall trend test for autocorrelated data. *Journal of Hydrology* 204(1–4): 182–196.
[9] P. K. Sen (1968). Estimates of the regression coefficient based on Kendall's tau. *Journal of the American Statistical Association* 63(324): 1379–1389.
[10] S. P. Lloyd (1982). Least squares quantization in PCM. *IEEE Transactions on Information Theory* 28(2): 129–137.
[11] P. J. Rousseeuw (1987). Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics* 20: 53–65.
[12] L. Breiman (2001). Random Forests. *Machine Learning* 45(1): 5–32.
[13] J. Aitchison (1986). *The Statistical Analysis of Compositional Data*. Chapman and Hall, London.
[14] W. H. Kruskal and W. A. Wallis (1952). Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association* 47(260): 583–621.
[15] S. Holm (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2): 65–70.
[16] J. G. MacKinnon and H. White (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics* 29(3): 305–325.
[17] A. P. Dempster, N. M. Laird and D. B. Rubin (1977). Maximum likelihood from incomplete data via the EM algorithm. *Journal of the Royal Statistical Society B* 39(1): 1–38.
[18] L. Hubert and P. Arabie (1985). Comparing partitions. *Journal of Classification* 2(1): 193–218.
[19] H. B. Mann and D. R. Whitney (1947). On a test of whether one of two random variables is stochastically larger than the other. *Annals of Mathematical Statistics* 18(1): 50–60.
[20] S. M. Lundberg and S.-I. Lee (2017). A Unified Approach to Interpreting Model Predictions. *Advances in Neural Information Processing Systems* 30 (NeurIPS 2017).
[21] C. C. Holt (2004). Forecasting seasonals and trends by exponentially weighted moving averages. *International Journal of Forecasting* 20(1): 5–10.
[22] R. J. Hyndman and G. Athanasopoulos (2021). *Forecasting: Principles and Practice*, 3rd edition. OTexts, Melbourne. https://otexts.com/fpp3/
[23] L. Kaufman and P. J. Rousseeuw (1990). *Finding Groups in Data: An Introduction to Cluster Analysis*. Wiley, New York.

## Team and contributions

**Team Spectrum.** The work was split in three parts, as in the project plan; the brief requires every member to be able to explain every module in the viva.

- **Ravi Abhinav (BT2024239).** Data handling, including the producer-coverage fix; the feedback loop (log transform, CLR, trajectories, income tiers); the 2019–2021 forecast.
- **N Munjikesh (BT2024247).** Mann–Kendall trend tests; OLS and the log-log elasticity; decoupling and Kruskal–Wallis; both clustering rounds; archetype naming and maps.
- **Rendla Venkata Pranav (BT2024221).** Both Random Forests and SHAP; the workflow diagram; report assembly; slides and the video edit.

The code, the tests and the first draft of this report were written with AI coding agents, mainly Claude Code (Anthropic's AI coding agent, models Claude Sonnet 5.5 and Opus 5.5), and also OpenAI Codex. Members used Gemini and ChatGPT to understand the statistical methods. Each member's AI disclosure statement is in Appendix A.

<!-- pagebreak -->

## Appendix A. AI disclosure statements and reproducibility

The course's AI disclosure statement, one per team member. Sections 1-4 follow the project record; the tools and the section 5 statement are each student's own.

<!-- small -->

### AI disclosure statement: Ravi Abhinav

DAS732 - Term 1 - 2026-27, IIITB. **Project & Report AI Disclosure Statement** (Team Spectrum, assignment A3).

**Name of Student:** Ravi Abhinav

**Roll Number:** BT2024239

**Role in the project:** Data handling, including the producer-coverage fix; the feedback loop (log transform, CLR, trajectories, income tiers); the 2019–2021 forecast.

**1. Data Processing and Python Code Generation**

- **Tool(s) Used:** Claude Code (Anthropic's AI coding agent).
- **Specific Applications:**
- [ ] None
- [x] Data cleaning, filtering, or restructuring scripts (Pandas / NumPy)
- [x] Plot/Chart generation boilerplate (Matplotlib / Seaborn / Plotly)
- [x] Statistical calculation code (SciPy / Statsmodels)
- [x] Debugging error logs or fixing code syntax
- **Prompts Used & Modification Level:** Step-by-step requests to implement each phase of the project plan (data cleaning, features, statistics, models, figures, audits, report generator). The agent wrote the scripts; the team ran them and they are checked by automated tests, a number audit and a figure audit. The code has not been reviewed line by line by every team member.

**2. Interactive Web Dashboards (JavaScript)**

- **Tool(s) Used:** None.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** No JavaScript was written. The choropleth maps are built from Python with plotly.

**3. Visual Analytics Intelligence Tooling (Tableau)**

- **Tool(s) Used:** None in A3.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** Tableau was used in A1 only; A1 has its own disclosure statements.

**4. Report Writing, Data Analysis, and Documentation**

- **Tool(s) Used:** Claude Code (Anthropic's AI coding agent); Gemini (Google).
- **Specific Applications:**
- [ ] None
- [x] Outlining the structure of the data analysis report
- [x] Drafting descriptions of visual patterns, trends, or dashboard anomalies
- [x] Translating statistical findings into non-technical stakeholder language
- [x] Proofreading, tone refinement, and formatting text
- [x] Generating inline JSDoc or Python docstrings / comments
- **Description of AI Involvement:** The agent drafted the report, the slides and the speaker notes from the files in `results/` (the report is generated by `src/report.py`, so every number is read from those files, not typed). The text is AI-drafted, not only polished, and contains verbatim AI text throughout. The team has not yet reviewed every sentence. Gemini (Google) was used to understand the statistical methods.

**5. Integrity and Originality Validation**

- **Core Logic & Analysis Statement:** I was primarily responsible for data handling, the producer-coverage fix, the feedback loop transformations (log transformation, centred log-ratio transformation, country trajectories and income tiers), and the 2019–2021 forecasting analysis. I understand the rationale behind these transformations, the change in the unit of analysis from country-year observations to country-level trajectories, and the forecasting methods and their evaluation. I am able to explain the implementation choices, interpret the resulting visualizations and analytical findings, and take responsibility for verifying the results associated with my assigned modules. AI tools assisted in generating the implementation code and documentation, but I am responsible for understanding and defending the analytical decisions and conclusions.
- **Link to Chat Transcripts (If applicable):** none.

### AI disclosure statement: N Munjikesh

DAS732 - Term 1 - 2026-27, IIITB. **Project & Report AI Disclosure Statement** (Team Spectrum, assignment A3).

**Name of Student:** N Munjikesh

**Roll Number:** BT2024247

**Role in the project:** Mann–Kendall trend tests; OLS and the log-log elasticity; decoupling and Kruskal–Wallis; both clustering rounds; archetype naming and maps.

**1. Data Processing and Python Code Generation**

- **Tool(s) Used:** Claude Code (Anthropic's AI coding agent).
- **Specific Applications:**
- [ ] None
- [x] Data cleaning, filtering, or restructuring scripts (Pandas / NumPy)
- [x] Plot/Chart generation boilerplate (Matplotlib / Seaborn / Plotly)
- [x] Statistical calculation code (SciPy / Statsmodels)
- [x] Debugging error logs or fixing code syntax
- **Prompts Used & Modification Level:** Step-by-step requests to implement each phase of the project plan (data cleaning, features, statistics, models, figures, audits, report generator). The agent wrote the scripts; the team ran them and they are checked by automated tests, a number audit and a figure audit. The code has not been reviewed line by line by every team member.

**2. Interactive Web Dashboards (JavaScript)**

- **Tool(s) Used:** None.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** No JavaScript was written. The choropleth maps are built from Python with plotly.

**3. Visual Analytics Intelligence Tooling (Tableau)**

- **Tool(s) Used:** None in A3.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** Tableau was used in A1 only; A1 has its own disclosure statements.

**4. Report Writing, Data Analysis, and Documentation**

- **Tool(s) Used:** Claude Code (Anthropic's AI coding agent); Gemini (Google).
- **Specific Applications:**
- [ ] None
- [x] Outlining the structure of the data analysis report
- [x] Drafting descriptions of visual patterns, trends, or dashboard anomalies
- [x] Translating statistical findings into non-technical stakeholder language
- [x] Proofreading, tone refinement, and formatting text
- [x] Generating inline JSDoc or Python docstrings / comments
- **Description of AI Involvement:** The agent drafted the report, the slides and the speaker notes from the files in `results/` (the report is generated by `src/report.py`, so every number is read from those files, not typed). The text is AI-drafted, not only polished, and contains verbatim AI text throughout. The team has not yet reviewed every sentence. Gemini (Google) was used to understand the statistical methods.

**5. Integrity and Originality Validation**

- **Core Logic & Analysis Statement:** I was primarily responsible for the statistical analyses, including Mann–Kendall trend tests, OLS regression, log-log elasticity analysis, decoupling analysis, and Kruskal–Wallis tests. I also worked on both clustering iterations, including model comparison, archetype identification, naming and geographical visualizations. I understand the statistical methods used, their underlying assumptions, the interpretation of their outputs, and the reasoning behind the analytical choices. I take responsibility for explaining and verifying the findings associated with my assigned modules. AI tools assisted in generating implementation code and drafting documentation, but I am responsible for understanding and defending the methods, interpretations and conclusions.
- **Link to Chat Transcripts (If applicable):** none.

### AI disclosure statement: Rendla Venkata Pranav

DAS732 - Term 1 - 2026-27, IIITB. **Project & Report AI Disclosure Statement** (Team Spectrum, assignment A3).

**Name of Student:** Rendla Venkata Pranav

**Roll Number:** BT2024221

**Role in the project:** Both Random Forests and SHAP; the workflow diagram; report assembly; slides and the video edit.

**1. Data Processing and Python Code Generation**

- **Tool(s) Used:** OpenAI Codex and Claude Code (Anthropic's AI coding agent).
- **Specific Applications:**
- [ ] None
- [x] Data cleaning, filtering, or restructuring scripts (Pandas / NumPy)
- [x] Plot/Chart generation boilerplate (Matplotlib / Seaborn / Plotly)
- [x] Statistical calculation code (SciPy / Statsmodels)
- [x] Debugging error logs or fixing code syntax
- **Prompts Used & Modification Level:** Step-by-step requests to implement each phase of the project plan (data cleaning, features, statistics, models, figures, audits, report generator). The agent wrote the scripts; the team ran them and they are checked by automated tests, a number audit and a figure audit. The code has not been reviewed line by line by every team member.

**2. Interactive Web Dashboards (JavaScript)**

- **Tool(s) Used:** None.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** No JavaScript was written. The choropleth maps are built from Python with plotly.

**3. Visual Analytics Intelligence Tooling (Tableau)**

- **Tool(s) Used:** None in A3.
- **Specific Applications:**
- [x] None
- **Description of AI Involvement:** Tableau was used in A1 only; A1 has its own disclosure statements.

**4. Report Writing, Data Analysis, and Documentation**

- **Tool(s) Used:** OpenAI Codex and Claude Code (Anthropic's AI coding agent); ChatGPT (OpenAI).
- **Specific Applications:**
- [ ] None
- [x] Outlining the structure of the data analysis report
- [x] Drafting descriptions of visual patterns, trends, or dashboard anomalies
- [x] Translating statistical findings into non-technical stakeholder language
- [x] Proofreading, tone refinement, and formatting text
- [x] Generating inline JSDoc or Python docstrings / comments
- **Description of AI Involvement:** The agent drafted the report, the slides and the speaker notes from the files in `results/` (the report is generated by `src/report.py`, so every number is read from those files, not typed). The text is AI-drafted, not only polished, and contains verbatim AI text throughout. The team has not yet reviewed every sentence. ChatGPT (OpenAI) was used to understand the statistical methods.

**5. Integrity and Originality Validation**

- **Core Logic & Analysis Statement:** I was primarily responsible for implementing both Random Forest models, conducting SHAP-based feature interpretation, preparing the visual analytics workflow diagram, and coordinating report assembly, presentation slides and video editing. I understand the modelling approach, the distinction between the two Random Forest iterations, the interpretation of feature importance and SHAP outputs, and the role of the workflow in connecting the two visual analytics iterations. I take responsibility for explaining and verifying the findings associated with my assigned modules. AI tools assisted in generating implementation code and drafting documentation, but I am responsible for understanding and defending the modelling decisions, interpretations and conclusions.
- **Link to Chat Transcripts (If applicable):** none.

<!-- /small -->

All 32 figures are files in the `images/` folder; this report prints 26 of them, and the other 6 repeat a table or another figure.

**Reproducibility.** `pip install -r requirements.txt`, then run `notebooks/A3_workflow.ipynb` top to bottom; it regenerates `data/processed/`, `images/` and `results/` from the raw CSV with random_state = 42. `python -m src.report` rebuilds this report. `pytest` covers every transform, guard and test.

## Appendix B. A1 report

The A1 report (*The World Energy Transition, 1990–2022*, Team Spectrum) is attached in full as `DAS732_A1_Report.pdf`; in the submitted PDF it follows this page. As the brief states, it is included for completeness and is not assessed as part of A3.
