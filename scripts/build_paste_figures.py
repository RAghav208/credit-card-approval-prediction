"""Re-render the 5 report figures AT paste size (6.2in wide) with fonts sized for it,
then pack them onto A4 with no wasted space."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path("/Users/raghavkejriwal/Projects/PADV activity 1")
OUT = ROOT / "outputs" / "figures_print"
OUT.mkdir(parents=True, exist_ok=True)
R = json.loads((ROOT / "outputs" / "results.json").read_text())
df = pd.read_csv(ROOT / "data" / "processed" / "credit_approval_clean.csv")

CM = R["confusion"]
MET = R["metrics"]
STAB = {r["Model"]: r for r in R["stability"]["table"]}

APPROVED, DENIED = "#2a78d6", "#eb6834"
INK, SECONDARY, MUTED = "#0b0b0b", "#52514e", "#7a7975"
GRID, BASELINE, SURFACE = "#d9d8d1", "#b0afa8", "#ffffff"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

W = 6.2  # every figure is rendered exactly this wide and pasted 1:1

# Fonts sized for a 6.2in-wide printed figure, not scaled down from a 12in one.
plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 11, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.titlepad": 8,
    "axes.labelsize": 11, "axes.labelcolor": SECONDARY, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "xtick.labelcolor": SECONDARY, "ytick.labelcolor": SECONDARY,
    "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
    "axes.edgecolor": BASELINE, "axes.linewidth": 1.0,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "grid.linewidth": 0.9,
    "legend.frameon": False, "legend.fontsize": 10.5,
})


def style(ax, xgrid=False):
    ax.set_axisbelow(True)
    ax.grid(axis="x" if xgrid else "y", color=GRID, linewidth=0.9)
    ax.grid(axis="y" if xgrid else "x", visible=False)


def boxpair(ax, data, colours=(APPROVED, DENIED), labels=("Approved", "Denied"), width=0.5):
    bp = ax.boxplot(data, patch_artist=True, widths=width, tick_labels=labels,
                    medianprops=dict(color=SURFACE, linewidth=2.2),
                    flierprops=dict(marker="o", markersize=2.6, markerfacecolor=MUTED,
                                    markeredgecolor="none", alpha=0.45))
    for patch, c in zip(bp["boxes"], colours):
        patch.set_facecolor(c)
        patch.set_edgecolor(SURFACE)
        patch.set_linewidth(1.2)
    for el in ("whiskers", "caps"):
        for item in bp[el]:
            item.set_color(BASELINE)
            item.set_linewidth(1.1)
    return bp


def save(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=300, bbox_inches="tight", facecolor=SURFACE, pad_inches=0.06)
    plt.close(fig)
    print("  ", name)
    return p


print("re-rendering figures at paste size:")

# ---------------------------------------------------------------- 1 credit record
fig, ax = plt.subplots(figsize=(W, 2.72))
t = (df.groupby("PriorDefault_lbl")
       .agg(n=("Target", "size"), rate=("Target", "mean")))
t["rate"] *= 100
t = t.loc[["f  (adverse record)", "t  (clean record)"]]
labels = ["f\n(adverse record)", "t\n(clean record)"]
bars = ax.bar(labels, t["rate"], color=APPROVED, width=0.45)
for b, r, n in zip(bars, t["rate"], t["n"]):
    ax.text(b.get_x() + b.get_width() / 2, r + 3, f"{r:.1f}%", ha="center",
            fontsize=13, fontweight="bold", color=INK)
    ax.text(b.get_x() + b.get_width() / 2, 3.5, f"n={n}", ha="center",
            fontsize=10, color="#ffffff")
ax.axhline(44.5, color=MUTED, linewidth=1.2, linestyle=(0, (4, 3)))
ax.text(0.5, 47, "overall 44.5%", ha="center", fontsize=9.5, color=MUTED)
ax.set_ylim(0, 100)
ax.set_ylabel("Approval rate (%)")
ax.set_xlabel("PriorDefault (A9)")
ax.set_title("Approval rate by credit record")
style(ax)
save(fig, "p1_credit_record.png")

# ---------------------------------------------------------------- 2 income
fig, ax = plt.subplots(figsize=(W, 2.45))
data = [df.loc[df.ApprovalLabel == l, "Income"].replace(0, np.nan).dropna()
        for l in ("Approved", "Denied")]
boxpair(ax, data, width=0.45)
ax.set_yscale("log")
ax.set_ylabel("Income (log scale)")
ax.set_title("Income among applicants reporting any income")
z = df.groupby("ApprovalLabel")["Income"].apply(lambda s: (s == 0).mean() * 100)
ax.set_xlabel(f"Reporting zero income:  Approved {z['Approved']:.1f}%   ·   "
              f"Denied {z['Denied']:.1f}%", fontsize=10, labelpad=8)
style(ax)
save(fig, "p2_income.png")

# ---------------------------------------------------------------- 3 four panels
fig, axes = plt.subplots(2, 2, figsize=(W, 4.40))
for ax, (col, lab) in zip(axes.ravel(), [
        ("Debt", "Outstanding debt"), ("Age", "Age (years)"),
        ("YearsEmployed", "Years employed"), ("CreditScore", "Credit score")]):
    d = [df.loc[df.ApprovalLabel == l, col] for l in ("Approved", "Denied")]
    boxpair(ax, d, width=0.45)
    ax.set_title(f"{lab}\nmedian {np.median(d[0]):.2f} vs {np.median(d[1]):.2f}",
                 fontsize=10.5, pad=6)
    ax.tick_params(labelsize=9.5)
    style(ax)
fig.tight_layout(h_pad=1.6, w_pad=2.0)
save(fig, "p3_four_panels.png")

# ---------------------------------------------------------------- 4 confusion
fig, axes = plt.subplots(1, 2, figsize=(W, 2.65))
cmap = plt.matplotlib.colors.LinearSegmentedColormap.from_list("seq", SEQ)
for ax, name in zip(axes, ["Decision Tree", "SVM"]):
    c = CM[name]
    m = np.array([[c["tn"], c["fp"]], [c["fn"], c["tp"]]])
    ax.imshow(m, cmap=cmap)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(m[i, j]), ha="center", va="center", fontsize=19,
                    fontweight="bold",
                    color=INK if m[i, j] < m.max() * 0.55 else "#ffffff")
    ax.set_xticks([0, 1], ["Pred.\ndenied", "Pred.\napproved"], fontsize=9.5)
    ax.set_yticks([0, 1], ["Actual\ndenied", "Actual\napproved"], fontsize=9.5)
    ax.set_title(f"{name} — {MET[name]['Accuracy'] * 100:.1f}%", fontsize=11)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
fig.tight_layout(w_pad=2.5)
save(fig, "p4_confusion.png")

# ---------------------------------------------------------------- 5 baseline
fig, ax = plt.subplots(figsize=(W, 2.80))
names = ["One-rule\nbaseline", "SVM", "Decision\nTree"]
keys = ["One-rule baseline (A9 only)", "SVM", "Decision Tree"]
single = [R["baseline"]["accuracy_test"] * 100,
          MET["SVM"]["Accuracy"] * 100, MET["Decision Tree"]["Accuracy"] * 100]
mean = [STAB[k]["Accuracy"] * 100 for k in keys]
sd = [STAB[k]["Accuracy SD"] * 100 for k in keys]
x = np.arange(3)
w = 0.36
b1 = ax.bar(x - w / 2, single, w * 0.92, label="One test split", color="#c3c2b7")
b2 = ax.bar(x + w / 2, mean, w * 0.92, yerr=sd, capsize=4, label="50 splits (mean ± SD)",
            color=APPROVED, error_kw=dict(ecolor=SECONDARY, lw=1.2))
for b, v in zip(b1, single):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}", ha="center",
            fontsize=9.5, color=SECONDARY)
for b, v, e in zip(b2, mean, sd):
    ax.text(b.get_x() + b.get_width() / 2, v + e + 1.2, f"{v:.1f}", ha="center",
            fontsize=9.5, fontweight="bold", color=INK)
ax.set_xticks(x, names)
ax.set_ylim(0, 105)
ax.set_ylabel("Accuracy (%)")
ax.set_title("Neither model beats the one-rule baseline")
ax.legend(loc="lower right", fontsize=9.5)
style(ax)
save(fig, "p5_baseline.png")

# =====================================================================
# pack onto A4, tightly
# =====================================================================
A4_W, A4_H = 8.27, 11.69
MARGIN = 0.38
CAPTION_GAP, CUT_GAP = 0.20, 0.16

# Explicit page grouping: greedy first-fit wastes most of a page here, and the
# figures get cut out anyway, so sheet order does not have to match figure order.
PAGES = [
    [("p1_credit_record.png", "Figure 1: Approval rate by credit record (A9)"),
     ("p2_income.png", "Figure 2: Income by approval outcome"),
     ("p4_confusion.png", "Figure 4: Confusion matrices for both models")],
    [("p3_four_panels.png", "Figure 3: Debt, age, employment tenure and credit score by outcome"),
     ("p5_baseline.png", "Figure 5: Both models against the one-rule baseline")],
]

pdf_path = ROOT / "report" / "figures_to_paste.pdf"
with PdfPages(pdf_path) as pdf:
    for pno, items in enumerate(PAGES):
        page = plt.figure(figsize=(A4_W, A4_H), facecolor="white")
        y = A4_H - MARGIN
        if pno == 0:
            page.text(0.5, y / A4_H, "Figures to cut out and paste into the handwritten report",
                      ha="center", va="top", fontsize=10.5, color="#52514e", weight="bold")
            page.text(0.5, (y - 0.21) / A4_H,
                      "Print at 100% (do not use 'fit to page'). Cut along the dashed lines. "
                      "Write each caption underneath by hand.",
                      ha="center", va="top", fontsize=8.5, color="#898781", style="italic")
            y -= 0.52

        for name, cap in items:
            img = mpimg.imread(OUT / name)
            h, w = img.shape[0], img.shape[1]
            hi = W * h / w
            bottom = y - hi
            if bottom < MARGIN:
                raise SystemExit(f"'{name}' does not fit on page {pno + 1} "
                                 f"(needs {hi:.2f}in, {y - MARGIN:.2f}in left) "
                                 f"— rebalance PAGES or trim figure heights")
            ax = page.add_axes([(A4_W - W) / 2 / A4_W, bottom / A4_H, W / A4_W, hi / A4_H])
            ax.imshow(img)
            ax.axis("off")
            page.text(0.5, (bottom - 0.045) / A4_H, cap, ha="center", va="top",
                      fontsize=9, color="#0b0b0b", weight="bold")
            cut = bottom - CAPTION_GAP
            page.add_artist(plt.Line2D([MARGIN / A4_W, 1 - MARGIN / A4_W],
                                       [cut / A4_H, cut / A4_H], transform=page.transFigure,
                                       color="#c3c2b7", linestyle=(0, (5, 4)), linewidth=0.7))
            y = cut - CUT_GAP
        pdf.savefig(page)
        plt.close(page)
        print(f"   page {pno + 1}: {len(items)} figures, {y - MARGIN:.2f}in spare")

print(f"\nsaved -> {pdf_path}")
