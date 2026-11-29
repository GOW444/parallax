"""Figures for iteration 2: archetypes, fossil producers, RF v2 and the forecast."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src import config

KM_COLOR, GMM_COLOR = "#0072B2", "#D55E00"


def k_selection(km: pd.DataFrame, gmm: pd.DataFrame, chosen_k: int, method: str) -> Figure:
    """Four panels: K-means inertia and silhouette, GMM BIC and silhouette, per k.

    The two silhouette panels share the 0-0.5 scale and the Kaufman-Rousseeuw bands of the
    iteration 1 figure. With a y axis spanning only 0.13-0.14, a change of 0.01 looked like
    a swing, although every k lies in the 'no substantial structure' band.
    """
    method_label = {"kmeans": "K-means", "gmm": "diagonal GMM"}.get(method, method)
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True)
    panels = [
        (axes[0, 0], km, "inertia", KM_COLOR, "K-means: inertia (elbow)", "Within-cluster SS"),
        (axes[0, 1], km, "silhouette", KM_COLOR, "K-means: mean silhouette", "Mean silhouette"),
        (axes[1, 0], gmm, "bic", GMM_COLOR, "Diagonal GMM: BIC (lower is better)", "BIC"),
        (
            axes[1, 1],
            gmm,
            "silhouette",
            GMM_COLOR,
            "Diagonal GMM: mean silhouette",
            "Mean silhouette",
        ),
    ]
    flagged = None
    for ax, data, col, colour, title, ylabel in panels:
        ax.plot(data["k"], data[col], marker="o", color=colour, zorder=3)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.set_xticks(list(data["k"]))
        small = data[data["min_cluster_size"] < config.MIN_CLUSTER_SIZE]
        if not small.empty:
            flagged = ax.scatter(
                small["k"],
                small[col],
                s=150,
                facecolor="none",
                edgecolor="black",
                zorder=4,
                label=f"a cluster has < {config.MIN_CLUSTER_SIZE} countries",
            )
        if (method == "kmeans") == (colour == KM_COLOR):
            ax.axvline(chosen_k, color="#555555", linestyle="--", linewidth=1)
        if col == "silhouette":
            low, weak = (edge for edge, _ in config.SILHOUETTE_BANDS[:2])
            ax.axhspan(0, low, color="#F0F0F0", zorder=0)
            ax.axhspan(low, weak, color="#E3EEF7", zorder=0)
            ax.set_ylim(0, weak + 0.05)
            right = data["k"].max()
            ax.text(
                right,
                low - 0.012,
                "no substantial structure",
                ha="right",
                va="top",
                fontsize=8.5,
                color="#555555",
            )
            ax.text(
                right,
                weak - 0.012,
                "weak structure",
                ha="right",
                va="top",
                fontsize=8.5,
                color="#555555",
            )
    for ax in axes.ravel():
        ax.set_xlabel("Number of clusters k")
        ax.tick_params(labelbottom=True)
    if flagged is not None:
        # below the panels: inside an axes the legend covered a data point
        fig.legend([flagged], [flagged.get_label()], loc="lower center", frameon=False, ncol=1)
    fig.suptitle(
        f"Choosing the archetype model: {method_label} with k = {chosen_k} (dashed line)",
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def silhouette_comparison(rows: list[tuple[str, float]]) -> Figure:
    """Horizontal bars of mean silhouette for the same countries in different feature spaces."""
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    labels = [r[0] for r in rows]
    values = [r[1] for r in rows]
    bars = ax.barh(labels, values, color=["#999999", "#0072B2"][: len(rows)])
    for bar, v in zip(bars, values, strict=True):
        ax.text(v + 0.005, bar.get_y() + bar.get_height() / 2, f"{v:.2f}", va="center")
    for edge, _ in config.SILHOUETTE_BANDS[:2]:
        ax.axvline(edge, color="#BBBBBB", linestyle=":", linewidth=1)
    ax.set_xlim(0, 0.6)
    ax.set_xlabel("Mean silhouette (0.25 = no substantial structure, 0.50 = reasonable)")
    ax.set_ylabel("Clustering input")
    ax.set_title("Same countries, two feature spaces: how well-separated are the clusters?")
    ax.invert_yaxis()
    fig.tight_layout()
    return fig


def archetype_profiles(centroids: pd.DataFrame, names: list[str], sizes: list[int]) -> Figure:
    """Heatmap of standardised centroids (rows = archetype, columns = feature, grouped)."""
    cols = list(centroids.columns)
    fig, ax = plt.subplots(figsize=(13, 4.6))
    limit = float(np.abs(centroids.to_numpy()).max())
    image = ax.imshow(
        centroids.to_numpy(), cmap=config.DIVERGING_CMAP, vmin=-limit, vmax=limit, aspect="auto"
    )
    ax.grid(False)
    ax.set_xticks(
        range(len(cols)), labels=[config.ARCHETYPE_LABELS[c] for c in cols], rotation=40, ha="right"
    )
    ax.set_yticks(
        range(len(names)),
        labels=[
            f"A{i + 1} {name} (n = {n})"
            for i, (name, n) in enumerate(zip(names, sizes, strict=True))
        ],
    )
    for i in range(centroids.shape[0]):
        for j in range(centroids.shape[1]):
            ax.text(j, i, f"{centroids.iat[i, j]:.1f}", ha="center", va="center", fontsize=8)
    split = len(config.ARCHETYPE_TRAJECTORY_COLS) - 0.5
    ax.axvline(split, color="black", linewidth=2)
    ax.set_xlabel("Features: left of the black line = trajectory, right = CLR of 2018 mix")
    ax.set_ylabel("Archetype")
    ax.set_title("Archetype profiles: centroid in standard deviations from the all-country mean")
    fig.colorbar(image, ax=ax, label="Standardised centroid (z)", fraction=0.025, pad=0.01)
    fig.tight_layout()
    return fig


def archetype_small_multiples(
    series: pd.DataFrame, names: dict[int, str], colours: list[str]
) -> Figure:
    """Median and IQR of the low-carbon share per archetype per year, shared y axis.

    A 2 x 3 grid (the sixth cell holds the reading guide) instead of five narrow panels in a
    row: the figure is about twice as tall, so it stays legible when it is printed one page
    wide, and each panel title carries the archetype's rule-based name.
    """
    ids = sorted(series["archetype"].unique())
    ncols = 3
    nrows = -(-len(ids) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(11, 3.7 * nrows), sharey=True, squeeze=False)
    flat = axes.ravel()
    for ax, a, colour in zip(flat, ids, colours, strict=False):
        d = series[series["archetype"] == a]
        ax.fill_between(d["year"], d["q25"], d["q75"], color=colour, alpha=0.25, linewidth=0)
        ax.plot(d["year"], d["median"], color=colour, linewidth=2.4)
        ax.set_title(f"A{a} {names.get(a, '')}\n(n = {int(d['n'].iloc[0])})", fontsize=10)
        ax.set_xlabel("Year")
        ax.set_xticks([2000, 2010, 2020])
        ax.set_ylabel("Low-carbon share (%)")
        ax.set_ylim(0, 100)
    for ax in flat[len(ids) :]:
        ax.axis("off")
        ax.text(
            0.0,
            0.62,
            "Line: median of the archetype's countries.\n"
            "Band: middle 50% (interquartile range).\n"
            "All panels share one y axis, so levels\ncan be compared directly.",
            transform=ax.transAxes,
            fontsize=10,
            va="center",
            color="#444444",
        )
    fig.suptitle("Low-carbon share of electricity by archetype, 2000-2021", fontweight="bold")
    fig.tight_layout()
    return fig


def producers_carbon(data: pd.DataFrame, test: dict) -> Figure:
    """Box + strip of 2018 grid carbon intensity, fossil producers vs the rest."""
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    groups = [("Other countries", False, "#56B4E9"), ("Fossil producers", True, "#D55E00")]
    rng = np.random.default_rng(config.SEED)
    for pos, (_, flag, colour) in enumerate(groups):
        vals = data.loc[data["producer"] == flag, "carbon_intensity_elec"].to_numpy()
        ax.boxplot(
            vals,
            positions=[pos],
            widths=0.5,
            showfliers=False,
            medianprops={"color": "black", "linewidth": 2},
        )
        ax.scatter(
            pos + rng.uniform(-0.18, 0.18, len(vals)),
            vals,
            s=16,
            color=colour,
            edgecolor="#333333",
            linewidth=0.3,
            alpha=0.8,
            zorder=3,
        )
    ax.set_xticks(
        [0, 1],
        labels=[f"{g[0]}\n(n = {(data['producer'] == g[1]).sum()})" for g in groups],
    )
    ax.set_xlabel("Group (producer = mean fossil production >= own energy use, 2000-16)")
    ax.set_ylabel("Carbon intensity of electricity, 2018 (gCO2/kWh)")
    ax.set_title(
        f"Fossil producers vs the rest: medians {test['median_in']:.0f} vs "
        f"{test['median_out']:.0f} gCO2/kWh\nMann-Whitney p = {test['p']:.2g}, "
        f"rank-biserial r = {test['rank_biserial']:.2f}",
        fontsize=11,
    )
    fig.tight_layout()
    return fig


def rf_improvement(per_fold: pd.DataFrame, summary: dict) -> Figure:
    """R² and MAE per model (mean +- fold sd), with the paired fold-by-fold lines."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    models_ = ["baseline", "v1", "v2"]
    labels = ["Mean predictor", "RF v1 (2018 levels)", "RF v2 (+ history, context)"]
    colours = ["#BBBBBB", "#56B4E9", "#0072B2"]
    for ax, metric, ylabel in (
        (axes[0], "r2", "Cross-validated R² (higher is better)"),
        (axes[1], "mae", "Cross-validated MAE, gCO2/kWh (lower is better)"),
    ):
        means = [per_fold[f"{m}_{metric}"].mean() for m in models_]
        sds = [per_fold[f"{m}_{metric}"].std(ddof=1) for m in models_]
        ax.bar(range(3), means, yerr=sds, capsize=5, color=colours, edgecolor="#333333")
        for fold in per_fold.itertuples():
            ax.plot(
                [1, 2],
                [getattr(fold, f"v1_{metric}"), getattr(fold, f"v2_{metric}")],
                color="#555555",
                linewidth=0.8,
                marker="o",
                markersize=3,
                alpha=0.7,
            )
        ax.set_xticks(range(3), labels=labels, fontsize=8.5)
        ax.set_xlabel("Model (grey lines join the same fold)")
        ax.set_ylabel(ylabel)
        ax.axhline(0, color="#999999", linewidth=0.6)
    axes[0].set_title(
        f"R²: v1 {summary['v1_r2_mean']:.2f} -> v2 {summary['v2_r2_mean']:.2f}", fontsize=11
    )
    axes[1].set_title(
        f"MAE: v1 {summary['v1_mae_mean']:.0f} -> v2 {summary['v2_mae_mean']:.0f} gCO2/kWh",
        fontsize=11,
    )
    fig.suptitle(
        f"Random Forest before and after the feedback loop (same {summary['n']} countries, "
        f"same {summary['n_folds']} folds)",
        fontweight="bold",
    )
    fig.tight_layout()
    return fig


def rf_importance_v2(importance: pd.DataFrame, history_cols: list[str]) -> Figure:
    """Held-out permutation importance of RF v2; history/context features highlighted."""
    data = importance.sort_values("mean")
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    colours = ["#0072B2" if f in history_cols else "#BBBBBB" for f in data["feature"]]
    ax.barh(
        [config.FEATURE_SHORT.get(f, f) for f in data["feature"]],
        data["mean"],
        xerr=data["sd"],
        color=colours,
        edgecolor="#333333",
        capsize=3,
    )
    ax.axvline(0, color="#555555", linewidth=0.8)
    ax.set_xlabel("Rise in held-out MAE when the feature is shuffled (gCO2/kWh, mean +- sd)")
    ax.set_ylabel("Feature (blue = added by the feedback loop)")
    ax.set_title("What RF v2 relies on: permutation importance on held-out folds")
    fig.tight_layout()
    return fig


def forecast_vs_actual(
    series_by_group: dict, forecasts: pd.DataFrame, best: dict, colours: list[str]
) -> Figure:
    """Per group: (top) the 2000-18 training line with the 2019-21 forecasts and actual
    values; (bottom) the same, zoomed on 2015-21 with its own y scale.

    Why the zoom row: on the full 0-100% scale the three test years are a sliver and the four
    methods lie on top of each other, so the figure could not answer its own question (did any
    method beat the naive last value?).
    """
    from src import forecast as fc

    groups = list(series_by_group)
    n = len(groups)
    # no shared y axis: each zoom panel has its own scale (a shared row forced every panel onto
    # the last one's range, which left three of the five empty)
    fig, axes = plt.subplots(2, n, figsize=(3.1 * n, 7.4), squeeze=False)
    styles = {"naive": ":", "holt": "--", "holt_damped": "-.", "arima_110": "-"}
    zoom_from = config.PRE2019_MAX_YEAR - 3
    for col, (group, colour) in enumerate(zip(groups, colours, strict=False)):
        series = series_by_group[group]
        train = series[series.index <= config.PRE2019_MAX_YEAR]
        test = series[series.index > config.PRE2019_MAX_YEAR]
        zoom_values = list(train[train.index >= zoom_from].to_numpy()) + list(test.to_numpy())
        for row in (0, 1):
            ax = axes[row, col]
            shown = train if row == 0 else train[train.index >= zoom_from]
            ax.plot(
                shown.index, shown.to_numpy(), color=colour, linewidth=2.2, label="Training 2000-18"
            )
            ax.scatter(
                test.index,
                test.to_numpy(),
                color="black",
                zorder=5,
                s=34 if row else 18,
                label="Actual 2019-21",
            )
            for method in fc.METHODS:
                d = forecasts[(forecasts["group"] == group) & (forecasts["method"] == method)]
                ax.plot(
                    d["year"],
                    d["forecast"],
                    color="#444444",
                    linestyle=styles[method],
                    linewidth=1.5,
                    label=fc.METHOD_LABELS[method],
                )
                if row == 1:
                    zoom_values += list(d["forecast"])
                if method == "arima_110":
                    ax.fill_between(
                        d["year"],
                        d["forecast"] - d["pi_half_width"],
                        d["forecast"] + d["pi_half_width"],
                        color="#999999",
                        alpha=0.2,
                        label="ARIMA 95% interval",
                    )
            ax.axvline(2020, color="#D55E00", linewidth=0.9, linestyle=":")
            ax.axvspan(config.PRE2019_MAX_YEAR + 0.5, 2021.5, color="#F2F2F2", zorder=0)
            ax.set_xlabel("Year")
            ax.set_ylabel("Median low-carbon share (%)")
        top, bottom = axes[0, col], axes[1, col]
        top.set_title(f"{group}\nbest: {fc.METHOD_LABELS[best[group]]}", fontsize=10)
        top.set_xticks([2000, 2010, 2020])
        top.set_ylim(0, 100)
        pad = max(0.6, 0.18 * (max(zoom_values) - min(zoom_values)))
        bottom.set_ylim(min(zoom_values) - pad, max(zoom_values) + pad)
        bottom.set_xlim(zoom_from - 0.3, 2021.8)
        bottom.set_xticks([zoom_from, 2018, 2020])
        bottom.set_title(f"zoom {zoom_from}-2021 (own y scale)", fontsize=9, color="#444444")
    # one legend under the panels: inside a panel it sat on the training line
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=9, frameon=False)
    fig.suptitle(
        "Forecast vs reality: trained on 2000-2018, tested on 2019-2021 "
        "(grey band = ARIMA 95% interval, orange line = 2020)",
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig
