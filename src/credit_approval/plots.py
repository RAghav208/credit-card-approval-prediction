"""All analysis figures. Every function returns a matplotlib figure and saves a PNG."""
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import roc_curve
from sklearn.tree import plot_tree

from . import config
from .data import approval_rate

CLASS_COLOURS = {"Approved": config.APPROVED_COLOUR, "Denied": config.DENIED_COLOUR}


def apply_style():
    """One chart style shared by the notebook, the report and the slides."""
    plt.rcParams.update({
        "figure.facecolor": config.SURFACE, "axes.facecolor": config.SURFACE,
        "savefig.facecolor": config.SURFACE,
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.titlecolor": config.INK, "axes.titlepad": 12,
        "axes.labelsize": 10, "axes.labelcolor": config.SECONDARY, "text.color": config.INK,
        "xtick.color": config.MUTED, "ytick.color": config.MUTED,
        "xtick.labelcolor": config.SECONDARY, "ytick.labelcolor": config.SECONDARY,
        "xtick.labelsize": 9, "ytick.labelsize": 9,
        "axes.edgecolor": config.BASELINE_GREY, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": config.GRID, "grid.linewidth": 0.8,
        "legend.frameon": False, "legend.fontsize": 9,
        "figure.dpi": 110,
    })


def _grid(ax, xgrid=False):
    ax.set_axisbelow(True)
    ax.grid(axis="x" if xgrid else "y", color=config.GRID, linewidth=0.8)
    ax.grid(axis="y" if xgrid else "x", visible=False)
    return ax


def save(fig, name, directory=None):
    directory = directory or config.FIGURE_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=config.SURFACE)
    return path


def _boxes(ax, data, colours, labels, width=0.45, showfliers=True):
    bp = ax.boxplot(data, patch_artist=True, widths=width, tick_labels=labels,
                    showfliers=showfliers,
                    medianprops=dict(color=config.SURFACE, linewidth=1.8),
                    flierprops=dict(marker="o", markersize=3.5, markerfacecolor=config.MUTED,
                                    markeredgecolor="none", alpha=0.55))
    for patch, colour in zip(bp["boxes"], colours):
        patch.set_facecolor(colour)
        patch.set_edgecolor(config.SURFACE)
    for element in ("whiskers", "caps"):
        for item in bp[element]:
            item.set_color(config.BASELINE_GREY)
    return bp


def missing_values(missing):
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    d = missing.sort_values("Missing")
    bars = ax.barh(d.index, d["Missing"], color=config.APPROVED_COLOUR, height=0.62)
    for bar, pct in zip(bars, d["% of rows"]):
        ax.text(bar.get_width() + 0.25, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width())}  ({pct:.1f}%)", va="center",
                fontsize=9, color=config.SECONDARY)
    ax.set_xlim(0, d["Missing"].max() * 1.30)
    ax.set_xlabel("Missing values")
    ax.set_title("Missing values are confined to 7 of 16 columns, none above 2%")
    _grid(ax, xgrid=True)
    save(fig, "fig01_missing_values.png")
    return fig


def target_distribution(df):
    counts = df["ApprovalLabel"].value_counts()
    values = [int(counts["Approved"]), int(counts["Denied"])]
    fig, ax = plt.subplots(figsize=(5.4, 4.0))
    bars = ax.bar(["Approved", "Denied"], values,
                  color=[config.APPROVED_COLOUR, config.DENIED_COLOUR], width=0.5)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 6,
                f"{v}\n{v / len(df) * 100:.1f}%", ha="center", fontsize=10,
                color=config.INK, linespacing=1.4)
    ax.set_ylim(0, max(values) * 1.22)
    ax.set_ylabel("Applications")
    ax.set_title("The outcome is close to balanced")
    _grid(ax)
    save(fig, "fig02_target_distribution.png")
    return fig


def rate_by_category(df, column, title, xlabel, filename, order=None, figsize=(6.6, 4.2)):
    table = approval_rate(df, column)
    if order:
        table = table.loc[[o for o in order if o in table.index]]
    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.bar(table.index.astype(str), table["Approval rate %"],
                  color=config.APPROVED_COLOUR, width=0.5)
    for bar, rate, n in zip(bars, table["Approval rate %"], table["Applications"]):
        ax.text(bar.get_x() + bar.get_width() / 2, rate + 1.6, f"{rate:.1f}%",
                ha="center", fontsize=10, color=config.INK)
        ax.text(bar.get_x() + bar.get_width() / 2, 1.5, f"n={n}", ha="center",
                fontsize=8, color="#ffffff")
    overall = df["Target"].mean() * 100
    ax.axhline(overall, color=config.MUTED, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(ax.get_xlim()[1], overall + 1.2, f"overall {overall:.1f}%", ha="right",
            fontsize=8.5, color=config.MUTED)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Approval rate")
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    _grid(ax)
    save(fig, filename)
    return fig, table


def income(df):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))

    ax = axes[0]
    bins = np.concatenate([[0], np.logspace(0, 5, 26)])
    for label in ("Approved", "Denied"):
        ax.hist(df.loc[df.ApprovalLabel == label, "Income"], bins=bins, alpha=0.75,
                label=label, color=CLASS_COLOURS[label], edgecolor=config.SURFACE, linewidth=0.8)
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlabel("Income (symmetric log scale)")
    ax.set_ylabel("Applications")
    ax.set_title("Denied applicants cluster at zero income")
    ax.legend(loc="upper right")
    _grid(ax)

    ax = axes[1]
    data = [df.loc[df.ApprovalLabel == l, "Income"].replace(0, np.nan).dropna()
            for l in ("Approved", "Denied")]
    _boxes(ax, data, [config.APPROVED_COLOUR, config.DENIED_COLOUR], ["Approved", "Denied"])
    ax.set_yscale("log")
    ax.set_ylabel("Income (log scale, zero incomes excluded)")
    ax.set_title("Among earners, approved applicants report more")
    _grid(ax)

    fig.tight_layout()
    save(fig, "fig05_income_by_approval.png")
    return fig


def continuous_panels(df):
    panels = [("Debt", "Outstanding debt"), ("Age", "Age (years)"),
              ("YearsEmployed", "Years in current employment"),
              ("CreditScore", "Credit-history score")]
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0))
    rows = []
    for ax, (col, label) in zip(axes.ravel(), panels):
        data = [df.loc[df.ApprovalLabel == l, col] for l in ("Approved", "Denied")]
        parts = ax.violinplot(data, showextrema=False, widths=0.75)
        for body, colour in zip(parts["bodies"], [config.APPROVED_COLOUR, config.DENIED_COLOUR]):
            body.set_facecolor(colour)
            body.set_alpha(0.35)
            body.set_edgecolor(colour)
        _boxes(ax, data, [config.APPROVED_COLOUR, config.DENIED_COLOUR],
               ["Approved", "Denied"], width=0.16, showfliers=False)
        ax.set_ylabel(label)
        med = [float(np.median(d)) for d in data]
        ax.set_title(f"{label} — median {med[0]:.2f} vs {med[1]:.2f}")
        _grid(ax)
        rows.append((label, round(med[0], 2), round(med[1], 2),
                     round(float(data[0].mean()), 2), round(float(data[1].mean()), 2)))
    fig.tight_layout()
    save(fig, "fig06_continuous_by_approval.png")
    import pandas as pd
    summary = pd.DataFrame(rows, columns=["Variable", "Median (approved)", "Median (denied)",
                                          "Mean (approved)", "Mean (denied)"])
    return fig, summary


def categorical_panels(df):
    columns = ["EducationLevel", "Ethnicity", "Citizen", "BankCustomer"]
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6))
    overall = df["Target"].mean() * 100
    for ax, col in zip(axes.ravel(), columns):
        table = approval_rate(df, col, min_count=10)
        bars = ax.bar(table.index.astype(str), table["Approval rate %"],
                      color=config.APPROVED_COLOUR, width=0.6)
        for bar, rate in zip(bars, table["Approval rate %"]):
            ax.text(bar.get_x() + bar.get_width() / 2, rate + 1.8, f"{rate:.0f}",
                    ha="center", fontsize=8.5, color=config.SECONDARY)
        ax.axhline(overall, color=config.MUTED, linewidth=1, linestyle=(0, (4, 3)))
        ax.set_ylim(0, 100)
        ax.set_ylabel("Approval rate %")
        ax.set_title(f"{col}  (levels with n ≥ 10)")
        _grid(ax)
    fig.suptitle("Approval rate varies widely across categories — dashed line is the "
                 f"{overall:.1f}% overall rate", fontsize=12, fontweight="bold", y=1.01)
    fig.tight_layout()
    save(fig, "fig07_categorical_approval_rates.png")
    return fig


def correlation(df):
    corr = df[config.NUMERIC + ["Target"]].corr(method="spearman")
    fig, ax = plt.subplots(figsize=(6.8, 5.4))
    cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list(
        "div", [config.DENIED_COLOUR, "#f0efec", config.APPROVED_COLOUR])
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap=cmap, center=0, vmin=-1, vmax=1,
                square=True, linewidths=2, linecolor=config.SURFACE, ax=ax,
                annot_kws={"fontsize": 9}, cbar_kws={"shrink": 0.7, "label": "Spearman ρ"})
    ax.set_title("Spearman correlation — no multicollinearity worth worrying about")
    ax.tick_params(colors=config.SECONDARY)
    save(fig, "fig08_correlation_heatmap.png")
    return fig, corr


def decision_tree(tree_model, names, max_depth=2):
    fig, ax = plt.subplots(figsize=(13.5, 6.4))
    plot_tree(tree_model, feature_names=names, class_names=["Denied", "Approved"],
              filled=True, rounded=True, max_depth=max_depth, fontsize=10,
              impurity=False, proportion=True, ax=ax)
    ax.set_title(f"Decision tree — top {max_depth} levels of a fitted "
                 f"depth-{tree_model.get_depth()} tree", fontsize=12, fontweight="bold")
    save(fig, "fig09_decision_tree.png")
    return fig


def confusion_matrices(results, n_test):
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6))
    cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("seq", config.SEQUENTIAL)
    labels = [["True negative\n(correctly declined)", "False positive\n(wrongly approved)"],
              ["False negative\n(wrongly declined)", "True positive\n(correctly approved)"]]
    for ax, r in zip(axes, results):
        cm = r["_cm"]
        ax.imshow(cm, cmap=cmap)
        for i in range(2):
            for j in range(2):
                shade = config.INK if cm[i, j] < cm.max() * 0.55 else "#ffffff"
                ax.text(j, i - 0.10, str(cm[i, j]), ha="center", va="center",
                        fontsize=21, color=shade)
                ax.text(j, i + 0.24, labels[i][j], ha="center", va="center",
                        fontsize=7.5, color=shade, linespacing=1.35)
        ax.set_xticks([0, 1], ["Predicted\ndenied", "Predicted\napproved"])
        ax.set_yticks([0, 1], ["Actually\ndenied", "Actually\napproved"])
        ax.set_title(f"{r['Model']} — {r['Accuracy'] * 100:.1f}% accurate on "
                     f"{n_test} held-out applications")
        ax.grid(False)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.tight_layout()
    save(fig, "fig10_confusion_matrices.png")
    return fig


def comparison_and_roc(results, y_test):
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.6))
    shown = ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]
    colours = [config.APPROVED_COLOUR, config.DENIED_COLOUR]

    ax = axes[0]
    x = np.arange(len(shown))
    width = 0.36
    for i, (r, colour) in enumerate(zip(results, colours)):
        values = [r[m] for m in shown]
        bars = ax.bar(x + (i - 0.5) * width, values, width * 0.9, label=r["Model"], color=colour)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.012, f"{v:.3f}",
                    ha="center", fontsize=8, color=config.SECONDARY)
    ax.set_xticks(x, shown)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Score on held-out test set")
    ax.set_title("Decision Tree vs SVM")
    ax.legend(loc="lower right")
    _grid(ax)

    ax = axes[1]
    for r, colour in zip(results, colours):
        fpr, tpr, _ = roc_curve(y_test, r["_proba"])
        ax.plot(fpr, tpr, color=colour, linewidth=2,
                label=f"{r['Model']}  AUC {r['ROC-AUC']:.3f}")
    ax.plot([0, 1], [0, 1], color=config.MUTED, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(0.55, 0.48, "random screening", fontsize=8.5, color=config.MUTED, rotation=32)
    ax.set_xlabel("False positive rate  (wrongly approved)")
    ax.set_ylabel("True positive rate  (correctly approved)")
    ax.set_title("ROC — ranking quality at every threshold")
    ax.legend(loc="lower right")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    _grid(ax)
    ax.grid(axis="x", color=config.GRID, linewidth=0.8)

    fig.tight_layout()
    save(fig, "fig11_model_comparison_roc.png")
    return fig


def feature_importance(gini_top, perm):
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.2))

    ax = axes[0]
    d = gini_top.sort_values()
    bars = ax.barh(d.index, d.values, color=config.APPROVED_COLOUR, height=0.66)
    for bar, v in zip(bars, d.values):
        ax.text(bar.get_width() + d.max() * 0.015, bar.get_y() + bar.get_height() / 2,
                f"{v:.3f}", va="center", fontsize=8.5, color=config.SECONDARY)
    ax.set_xlim(0, d.max() * 1.18)
    ax.set_xlabel("Gini importance")
    ax.set_title("Decision Tree — encoded feature importance")
    _grid(ax, xgrid=True)

    ax = axes[1]
    top = perm.head(10).iloc[::-1]
    y = np.arange(len(top))
    h = 0.36
    ax.barh(y + h / 2, top["Decision Tree"], h * 0.92, label="Decision Tree",
            color=config.APPROVED_COLOUR)
    ax.barh(y - h / 2, top["SVM"], h * 0.92, label="SVM", color=config.DENIED_COLOUR)
    ax.set_yticks(y, top.index)
    ax.axvline(0, color=config.BASELINE_GREY, linewidth=0.9)
    ax.set_xlabel("Drop in F1 when the column is shuffled")
    ax.set_title("Permutation importance — by applicant characteristic")
    ax.legend(loc="lower right")
    _grid(ax, xgrid=True)

    fig.tight_layout()
    save(fig, "fig12_feature_importance.png")
    return fig


def fairness_audit(audit):
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4))
    for ax, col in zip(axes, config.PROTECTED):
        groups = audit.dropna(subset=[col]).groupby(col)
        keep = groups.size()[groups.size() >= 8].index
        table = groups[["Actual", "Predicted"]].mean().loc[keep] * 100
        x = np.arange(len(table))
        w = 0.36
        ax.bar(x - w / 2, table["Actual"], w * 0.92, label="Actual approval rate",
               color=config.APPROVED_COLOUR)
        ax.bar(x + w / 2, table["Predicted"], w * 0.92, label="Model approval rate",
               color=config.DENIED_COLOUR)
        for i, (a, p) in enumerate(zip(table["Actual"], table["Predicted"])):
            ax.text(i - w / 2, a + 1.6, f"{a:.0f}", ha="center", fontsize=8,
                    color=config.SECONDARY)
            ax.text(i + w / 2, p + 1.6, f"{p:.0f}", ha="center", fontsize=8,
                    color=config.SECONDARY)
        ax.set_xticks(x, table.index.astype(str))
        ax.set_ylim(0, 100)
        ax.set_ylabel("Approval rate %")
        ax.set_xlabel(f"{col} (levels with n ≥ 8 in the test set)")
        ax.set_title(f"Approval rate by {col}")
        ax.legend(loc="upper right")
        _grid(ax)
    fig.suptitle("Disparity audit — the model reproduces the approval gaps present in the data",
                 fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    save(fig, "fig13_fairness_audit.png")
    return fig


def baseline_stability(bench, raw_scores):
    names = list(raw_scores)
    colours = [config.MUTED, config.APPROVED_COLOUR, config.DENIED_COLOUR]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6))

    ax = axes[0]
    values = bench["Accuracy"].values
    bars = ax.bar(names, values, color=colours, width=0.5)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.012, f"{v * 100:.1f}%",
                ha="center", fontsize=10, color=config.INK)
    ax.set_ylim(0, 1.10)
    ax.set_ylabel("Accuracy")
    ax.set_title("One 138-row test split")
    ax.tick_params(axis="x", labelsize=8)
    _grid(ax)

    ax = axes[1]
    data = [raw_scores[n]["test_accuracy"] for n in names]
    parts = ax.violinplot(data, showextrema=False, widths=0.7)
    for body, colour in zip(parts["bodies"], colours):
        body.set_facecolor(colour)
        body.set_alpha(0.35)
        body.set_edgecolor(colour)
    _boxes(ax, data, colours, names, width=0.16, showfliers=False)
    for i, n in enumerate(names, start=1):
        ax.text(i, raw_scores[n]["test_accuracy"].mean() + 0.028,
                f"{raw_scores[n]['test_accuracy'].mean() * 100:.1f}%",
                ha="center", fontsize=9.5, color=config.INK)
    ax.set_ylabel("Accuracy")
    ax.set_title(f"Across {len(data[0])} splits (5-fold CV x {config.CV_REPEATS} repeats)")
    ax.tick_params(axis="x", labelsize=8)
    _grid(ax)

    fig.suptitle("A single split ranks these three approaches unreliably",
                 fontsize=12, fontweight="bold", y=1.02)
    fig.tight_layout()
    save(fig, "fig14_baseline_comparison.png")
    return fig
