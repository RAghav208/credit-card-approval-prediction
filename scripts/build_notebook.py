"""Generate notebooks/credit_card_approval.ipynb. Code cells call the credit_approval package."""
from pathlib import Path

import nbformat as nbf

CELLS = []


def md(text):
    CELLS.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(text):
    CELLS.append(nbf.v4.new_code_cell(text.strip("\n")))


md("""
# Predicting Credit-Card Approval

**Course** — Predictive Analytics and Data Visualization (25MCAAI302) · MCA (AIML), Semester III
**Assessment** — CA1: Predictive Analytics Challenge (Question 36 — Banking)
**Name** — Raghav Kejriwal  **USN** — 25MCAR0037
**Faculty** — Prof. Rahul Pawar

---

### Scenario

A financial institution wants a predictive screening system that flags whether a credit-card
application is likely to be approved, based on the applicant's characteristics.

### How this notebook is organised

The reusable logic lives in `src/credit_approval/` — `data.py` for loading and cleaning,
`features.py` for the preprocessing pipeline, `models.py` for the two classifiers and the
baseline, `evaluate.py` for metrics, and `plots.py` for the figures. This notebook is the
narrative: it calls those modules and interprets what comes back.

`scripts/run_analysis.py` runs the same pipeline end to end without the commentary.

| § | Step | Question requirement |
|---|------|----------------------|
| 1 | Dataset and provenance | — |
| 2 | Load and clean | Data cleaning, missing values, categorical variables |
| 3 | Exploratory Data Analysis | Characteristics associated with approval |
| 4 | Models | Build a Decision Tree **or** SVM (both are built) |
| 5 | Evaluation | Accuracy, precision, recall, F1, confusion matrix |
| 6 | Baseline check | — |
| 7 | Major factors and responsible screening | Key factors + discussion |
""")

# ------------------------------------------------------------------ setup
md("""
## 0 · Setup
""")

code("""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path.cwd().parent / "src"))
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from credit_approval import config, data, evaluate, models, plots
from credit_approval.features import feature_names

pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 140)
plots.apply_style()

print("random state:", config.RANDOM_STATE)
""")

# ------------------------------------------------------------------ 1
md("""
## 1 · Dataset and provenance

**Source** — UCI Machine Learning Repository, dataset 27: *Credit Approval*
(<https://archive.ics.uci.edu/dataset/27/credit+approval>). Donated by J. R. Quinlan and
used in his C4.5 decision-tree work. 690 real credit-card applications, 15 applicant
attributes and one approval decision.

### An important caveat about the column names

The UCI documentation states plainly:

> *"All attribute names and values have been changed to meaningless symbols to protect
> confidentiality of the data."*

So the raw file ships with columns named `A1`–`A16`, not `Income` or `Age`. The names used
throughout come from the **community interpretation** of the dataset that is widely used in
published tutorials. That interpretation is *inferred from the data's structure and value
ranges — it is not part of the official UCI release*, and it is documented here rather than
presented as fact.

The analysis is valid either way: the models are fitted on the values, not the labels. The
names simply make the findings readable.
""")

code("""
mapping = pd.DataFrame({
    "UCI code": [f"A{i}" for i in range(1, 17)],
    "Name used here": config.COLUMNS,
    "Note": [
        "2 levels — protected attribute",
        "Applicant age in years",
        "Outstanding debt",
        "3 levels — also read as residence/housing status in some sources",
        "3 levels — moves in lockstep with A4",
        "14 levels — highest-cardinality predictor",
        "9 levels — protected attribute",
        "Years in current employment",
        "t/f — see section 3.1, the label direction is inverted",
        "t/f — currently employed",
        "Integer 0-67, credit-history intensity",
        "t/f",
        "3 levels",
        "Postal area — dropped, see section 2.2",
        "Applicant income",
        "+ approved, - denied",
    ],
})
mapping
""")

# ------------------------------------------------------------------ 2
md("""
## 2 · Load and clean

### 2.1 Two things need attention on the way in

1. Missing values are encoded as the literal string `?`, not as blanks.
2. Because of those `?` characters, `Age` and `ZipCode` arrive as **text columns** even
   though they hold numbers. Left uncorrected, every numeric summary and every model would
   silently treat age as a category.

`data.load_raw()` handles both.
""")

code("""
raw = data.load_raw()
print(f"Rows: {raw.shape[0]}   Columns: {raw.shape[1]}   Duplicates: {raw.duplicated().sum()}")
raw.head()
""")

code("""
missing = data.missing_summary(raw)
rows_affected = raw.isna().any(axis=1).sum()
print(f"Cells missing  : {int(raw.isna().sum().sum())}")
print(f"Rows affected  : {rows_affected} ({rows_affected / len(raw) * 100:.1f}%)")
missing
""")

code("""
plots.missing_values(missing);
""")

md("""
**Reading this chart.** No column is more than 2% incomplete, and the missingness is
scattered across 37 of 690 rows rather than concentrated in one variable. Two consequences:

- **Do not drop the rows.** Deleting 37 rows would discard 5% of an already small dataset,
  including 5% of the approvals, for no real gain.
- **Imputation is low-risk here.** With so few values to fill, the choice of method cannot
  move the results much — exactly when a simple, explainable method beats a clever one.

### 2.2 Dropping `ZipCode` — a deliberate choice, not a convenience

`ZipCode` has 170 distinct values across 690 rows. One-hot encoding it would add ~170
columns to a 690-row dataset, so almost every level would be represented by a handful of
applications and the model would memorise postal areas instead of learning about applicants.

There is a second, more important reason. In consumer lending, postal area is a well-known
**proxy for geography and therefore for demographics**. A model that learns "applications
from area 00120 are declined" can reproduce historic geographic discrimination without ever
seeing a protected attribute directly. Dropping it is a modelling decision *and* a
responsible-screening decision.

### 2.3 Treatment of missing values and categorical variables

| Variable type | Method | Reasoning |
|---|---|---|
| Numeric (`Age`) | **Median** | Age is mildly skewed; the median is not dragged by the 80-year-old outliers and returns a plausible age. |
| Categorical | **Mode** | With ≤ 1.7% missing per column, the most frequent level is the lowest-variance guess available. |

Binary `t/f` flags map to `1/0`. Multi-level nominal variables are **one-hot encoded** —
they have no natural ordering, so label-encoding would invent an order the data does not
contain. The target maps `+/-` to `1/0`, making "approved" the positive class so precision
and recall read the way a credit officer would expect.

### 2.4 Two cleaning paths, on purpose

Imputation happens **twice**, for two different jobs:

- **For EDA** — applied up front to the whole dataset, so the exploratory charts describe
  one complete, consistent table.
- **For modelling** — placed *inside* the scikit-learn pipeline (`features.build_preprocessor`),
  so it is fitted on the training fold only. Imputing before splitting would let test-set
  information leak into training through the medians, quietly inflating every score.

All reported metrics come from the pipeline version.
""")

code("""
clean, imputation = data.clean(raw)
data.save_clean(clean)
print(f"columns dropped          : {config.DROPPED}")
print(f"remaining missing values : {int(clean.isna().sum().sum())}")
imputation
""")

# ------------------------------------------------------------------ 3
md("""
## 3 · Exploratory Data Analysis
""")

code("""
plots.target_distribution(clean);
print(clean["ApprovalLabel"].value_counts().to_string())
""")

md("""
The outcome is close to balanced, so accuracy is a meaningful headline metric here and no
resampling is required.

### 3.1 `PriorDefault` (A9) — the strongest signal, and a label that needs checking

This variable deserves care, because the community name attached to it is **misleading about
its direction**.

The name says "PriorDefault", which implies `t` = *has* a prior default. But the data says
the opposite: applicants coded `t` are approved **78.7%** of the time, and applicants coded
`f` only **7.0%** of the time. If `t` genuinely meant "has defaulted", this dataset would be
telling us that defaulters are approved eleven times more often than non-defaulters.

The reasonable reading is that **`t` marks a clean credit record and `f` marks an adverse
one** — the label's polarity is simply inverted relative to its name. Because UCI anonymised
the values as well as the names, this cannot be confirmed from the source documentation, so
the charts carry the raw codes alongside the inferred meaning rather than a bare "Yes/No"
that would assert more than is known.

What is *not* in doubt is the magnitude: whatever A9 records, it is the strongest single
predictor of approval in the dataset.
""")

code("""
_, prior_default = plots.rate_by_category(
    clean, "PriorDefault_lbl",
    "A9 splits the dataset almost in half — and almost decides the outcome",
    "PriorDefault (A9) — raw code and inferred meaning",
    "fig03_priordefault_approval.png",
    order=["f  (adverse record)", "t  (clean record)"], figsize=(7.4, 4.2))
prior_default
""")

code("""
one_rule = (clean["PriorDefault"] == "t").astype(int)
print(f"Accuracy of the one-rule baseline 'approve if A9 = t': "
      f"{(one_rule == clean['Target']).mean() * 100:.1f}%")
print(f"Approval-rate gap: "
      f"{prior_default['Approval rate %'].max() - prior_default['Approval rate %'].min():.1f} points")
""")

md("""
**Reading this chart.** A **71.7 percentage-point** gap, on a variable that splits the
applications into two groups of almost equal size (329 vs 361). A rule as crude as *"approve
if A9 = t"* already classifies **85.5%** of this dataset correctly on its own. That is a
genuinely high bar for the models to beat, and section 6 holds both of them against it.

### 3.2 Employment and income
""")

code("""
plots.rate_by_category(
    clean, "Employed_lbl", "Being currently employed roughly doubles the approval rate",
    "Currently employed", "fig04_employment_approval.png", order=["Yes", "No"]);
""")

md("""
Income is severely right-skewed — the median applicant reports **5** units while the maximum
is **100,000**. Plotted on a linear axis, 99% of applicants would compress into a single
stripe at the left edge, so a symmetric log scale is used. Zero incomes are common and are
preserved by `symlog` rather than dropped.
""")

code("""
plots.income(clean);
zero_income = clean.groupby("ApprovalLabel")["Income"].apply(lambda s: (s == 0).mean() * 100)
print("Share reporting zero income:")
print(zero_income.round(1).to_string())
""")

md("""
### 3.3 Debt, age, employment length and credit score
""")

code("""
_, continuous = plots.continuous_panels(clean)
continuous
""")

md("""
**Reading these panels.** `CreditScore` and `YearsEmployed` separate the two groups clearly.
`Debt` and `Age` overlap heavily: approved applicants are slightly older and carry slightly
*more* debt, which is the opposite of the naive expectation and worth stating. Higher debt
here plausibly indicates an established borrowing history rather than distress.

### 3.4 Categorical characteristics and correlations
""")

code("""
plots.categorical_panels(clean);
""")

code("""
_, corr = plots.correlation(clean)
print("Correlation with approval, strongest first:")
print(corr["Target"].drop("Target").sort_values(ascending=False).round(3).to_string())
""")

md("""
**Reading this heatmap.** The strongest numeric associations with approval are `CreditScore`
and `YearsEmployed`. Nothing exceeds ρ ≈ 0.4 between predictors, so there is no
multicollinearity that would destabilise the models. A diverging blue–orange scale with a
neutral grey midpoint is used because the sign of a correlation carries meaning; only the
lower triangle is drawn, since the upper is the same information mirrored.

### 3.5 EDA summary

| Characteristic | Association with approval | Strength |
|---|---|---|
| Credit record (`PriorDefault` / A9) | `t` → 78.7% approved; `f` → 7.0% | **Very strong** |
| Credit-history score | Higher score → higher approval | Strong |
| Years employed | Longer tenure → higher approval | Strong |
| Currently employed | Employed applicants approved roughly 2x as often | Strong |
| Income | Denied applicants concentrate at zero income | Moderate |
| Age | Approved applicants slightly older | Weak |
| Debt | Approved applicants carry slightly *more* debt | Weak |
| Drivers licence | Almost no difference | Negligible |

This ordering is a prediction. Sections 5–7 test it against what the fitted models use.
""")

# ------------------------------------------------------------------ 4
md("""
## 4 · Models

An 80/20 split, **stratified** on the outcome so training and test carry the same 44.5%
approval rate. The split happens **before** any imputation, scaling or encoding is fitted.

Both models are tuned by 5-fold cross-validation on the training set only, scored on **F1**
so the search balances catching approvable applicants against wrongly approving risky ones.

The two receive deliberately different numeric preprocessing. The tree is scale-invariant and
reads better with raw thresholds, so it gets unscaled values. The SVM measures distances, so
leaving `Income` on a 0–100,000 scale beside a 0–28 `Debt` column would let income dominate
the kernel for arithmetic reasons; its numeric features are log-compressed and standardised.
""")

code("""
X, y = data.features_target(raw)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=config.TEST_SIZE, stratify=y, random_state=config.RANDOM_STATE)

pd.DataFrame({
    "Rows": [len(X_train), len(X_test)],
    "Approved": [int(y_train.sum()), int(y_test.sum())],
    "Approval rate %": [round(y_train.mean() * 100, 1), round(y_test.mean() * 100, 1)],
}, index=["Training", "Test"])
""")

code("""
dt_search = models.tune_decision_tree(X_train, y_train)
dt = dt_search.best_estimator_
print(f"combinations tested: {len(dt_search.cv_results_['params'])}")
print(f"best CV F1         : {dt_search.best_score_:.4f}")
for k, v in dt_search.best_params_.items():
    print(f"  {k.replace('model__', ''):20s} {v}")
""")

code("""
svm_search = models.tune_svm(X_train, y_train)
svm = svm_search.best_estimator_
print(f"combinations tested: {len(svm_search.cv_results_['params'])}")
print(f"best CV F1         : {svm_search.best_score_:.4f}")
for k, v in svm_search.best_params_.items():
    print(f"  {k.replace('model__', ''):20s} {v}")
print(f"support vectors    : {int(svm.named_steps['model'].n_support_.sum())} of {len(X_train)}")
""")

md("""
The decision tree is the primary model here, for a reason that matters in this domain: a
lender that declines an application usually has to explain **why**. A tree produces that
explanation natively as a path of if/then rules, which is far closer to an adverse-action
notice than any coefficient vector.
""")

code("""
names = feature_names(dt)
tree_model = dt.named_steps["model"]
plots.decision_tree(tree_model, names)
print(f"depth {tree_model.get_depth()}, {tree_model.get_n_leaves()} leaves, "
      f"root split on {names[tree_model.tree_.feature[0]]}")
""")

code("""
from sklearn.tree import export_text
print(export_text(tree_model, feature_names=list(names), max_depth=2, decimals=1))
""")

md("""
The root splits on `PriorDefault_f <= 0.5`, i.e. "the adverse-record flag is off". That
branch holds 52.5% of the training applications and is 80.8% approved; the other branch is
89.8% denied. This text export is what an adverse-action explanation would be generated from.
""")

# ------------------------------------------------------------------ 5
md("""
## 5 · Evaluation

With **approved** as the positive class:

- **Accuracy** — share of all applications decided correctly. Trustworthy here only because
  the classes are near-balanced.
- **Precision** — of the applications the model approves, how many should have been
  approved. Low precision means **approving applicants who should have been declined** — the
  lender's credit-loss exposure.
- **Recall** — of the applications that should have been approved, how many the model
  catches. Low recall means **turning away creditworthy applicants**.
- **F1** — the harmonic mean, used as the tuning objective because both errors are costly.
- **ROC-AUC** — ranking quality across every threshold, independent of the 0.5 cut-off.
""")

code("""
results = [evaluate.score_model("Decision Tree", dt, X_train, y_train, X_test, y_test),
           evaluate.score_model("SVM", svm, X_train, y_train, X_test, y_test)]
evaluate.metrics_frame(results)
""")

code("""
plots.confusion_matrices(results, len(y_test));
for r in results:
    tn, fp, fn, tp = r["_cm"].ravel()
    print(f"{r['Model']:14s} wrongly approved: {fp:2d}   wrongly declined: {fn:2d}")
""")

code("""
plots.comparison_and_roc(results, y_test);
print("Overfitting check — training minus test accuracy:")
for r in results:
    gap = r["Train accuracy"] - r["Accuracy"]
    print(f"  {r['Model']:14s} {gap:+.4f}   {'healthy' if gap < 0.05 else 'watch'}")
""")

# ------------------------------------------------------------------ 6
md("""
## 6 · Are the models earning their complexity?

Section 3.1 found that the single rule *"approve if A9 = t"* classifies 85.5% of the full
dataset correctly. Any honest evaluation has to ask whether a tuned model beats that — and
the comparison must be made on the **same held-out applications**.

A single 138-row test set is also a thin basis for ranking three approaches, so the
comparison is repeated over **50 splits** (5-fold cross-validation, repeated 10 times). The
tuned hyperparameters are reused, which gives the models a slight optimistic bias — that only
strengthens the comparison if the baseline still holds up.
""")

code("""
baseline_pred = models.OneRuleBaseline().fit(X_train, y_train).predict(X_test)
bench = evaluate.baseline_comparison(y_test, baseline_pred, results)
bench
""")

code("""
candidates = {"One-rule baseline (A9 only)": models.OneRuleBaseline(),
              "Decision Tree": dt, "SVM": svm}
stability, raw_scores = evaluate.stability(candidates, X, y)
plots.baseline_stability(bench, raw_scores)
stability
""")

md("""
**This is the most important result in the notebook, and it is a negative one.**

Averaged over 50 splits, the one-rule baseline scores **85.51%** accuracy, the SVM **85.48%**,
and the Decision Tree **84.52%**. The standard deviations are all around 2.9 percentage
points — several times larger than the gaps between the three. **Neither tuned model beats a
single `if` statement on this dataset**, and the Decision Tree is marginally worse than one.

The left-hand panel shows why this check was necessary. There the baseline scored 91.3% and
the tree 87.0%, and a report quoting only those numbers would have drawn confident
conclusions from visible split-to-split noise.

**What this does and does not mean.** It does not mean the modelling was wasted, and it does
not mean the other 13 attributes are meaningless — section 3 showed several are clearly
associated with approval. It means they are **redundant given A9**: applicants whose credit
record is clean are mostly approved anyway, so knowing their income or employment tenure in
addition rarely changes the decision.

What the models still provide over the rule is real, and it is not accuracy:

- **A ranked score instead of a fixed verdict.** The rule offers one operating point. The
  models output a probability (ROC-AUC ≈ 0.95), so a lender can move the threshold to suit
  its risk appetite without rebuilding anything.
- **The finding itself**, which is not visible without building the models and testing them.
- **The fairness audit below**, which the rule cannot support at all.
""")

code("""
from sklearn.metrics import roc_auc_score
print(f"ROC-AUC, one-rule baseline : {roc_auc_score(y_test, baseline_pred):.4f}  (one fixed threshold)")
for r in results:
    print(f"ROC-AUC, {r['Model']:14s}: {r['ROC-AUC']:.4f}  (ranked probability score)")
""")

# ------------------------------------------------------------------ 7
md("""
## 7 · Major factors and responsible credit screening

### 7.1 Which characteristics the models actually use

Two views, because the models expose importance differently. **Gini importance** (tree only)
reports how much each encoded feature reduced impurity. **Permutation importance** shuffles
one *original* column and measures how far F1 falls — model-agnostic, so it gives the SVM a
ranking it does not otherwise have.
""")

code("""
gini = evaluate.gini_importance(tree_model, names)
gini_top = gini[gini > 0].head(12)
perm = evaluate.permutation_table({"Decision Tree": dt, "SVM": svm}, X_test, y_test)
plots.feature_importance(gini_top, perm)
perm
""")

md("""
The two measures tell subtly different stories, and the difference is the finding:

- **Within the tree's structure** (Gini), `PriorDefault` accounts for **74%** of all impurity
  reduction. `CreditScore` (0.09), `Debt` (0.08), `Income` (0.05) and `YearsEmployed` (0.02)
  share almost all of the remainder.
- **At the margin** (permutation), only `PriorDefault` matters — shuffling it costs ≈ 0.38 F1
  for both models, while **shuffling any other single column changes test F1 by less than
  0.01**, several of them slightly negative and so indistinguishable from noise.

Those results are not in conflict, and section 6 explains why. `PriorDefault` alone already
decides most applications. The other variables *are* used — the tree splits on `CreditScore`,
`Income`, `Debt` and `YearsEmployed` below its root — but they only resolve borderline cases,
and there are few enough of those that the aggregate score barely moves.

**The practical reading**: credit history is the gatekeeper, and income, employment tenure and
credit-history score decide the cases the gate does not settle by itself.

Two secondary observations:

- **Debt runs counter to intuition.** The approved group carries *more* debt (median 4.46 vs
  2.21), reading as an established borrowing history rather than distress.
- **Income matters at the bottom, not across the range.** 47.5% of denied applicants report
  zero income against 36.8% of approved ones, but among earners the distributions overlap.

### 7.2 The protected-attribute problem

This dataset contains **`Gender`** and **`Ethnicity`**. In a real lending context these are
protected characteristics: in India the RBI's Fair Practices Code for lenders, and
internationally instruments such as the US Equal Credit Opportunity Act, prohibit using them
in credit decisions. They are here because this is a 1980s research dataset, and the honest
thing is to test the question rather than quietly leave them in the feature matrix.
""")

code("""
fair_model, keep = models.decision_tree_without(
    config.PROTECTED, dt_search.best_params_, X_train, y_train)
fair_pred = fair_model.predict(X_test[keep])
fairness, flipped = evaluate.fairness_check(results[0], fair_pred, y_test)
print(f"decisions flipped: {flipped} of {len(y_test)}")
print(f"Gini given to Gender   : {gini.filter(like='Gender').sum():.4f}")
print(f"Gini given to Ethnicity: {gini.filter(like='Ethnicity').sum():.4f}")
fairness
""")

code("""
audit = raw.loc[X_test.index].copy()
audit["Actual"] = y_test.values
audit["Predicted"] = results[0]["_pred"]
plots.fairness_audit(audit);
""")

md("""
### 7.3 How predictive analytics supports responsible credit screening

**It makes the decision rule inspectable — and prices what that costs.** A human credit
officer's reasoning cannot be audited retrospectively. A fitted tree can be printed, and
section 7.1 turned "what drives approval" into a measured answer rather than an opinion. The
`export_text` output in section 4 is, quite literally, the set of reasons the model would give.

Section 6 complicates the choice of model, though, and the conclusion should follow the
evidence rather than convention. On a single split the SVM looked clearly better (0.906
accuracy against 0.870), but across 50 splits the two models and the baseline are
**statistically indistinguishable**. So the choice cannot honestly be made on accuracy. It
should be made on **what the model has to do**:

- Where a declined applicant must be given reasons, the **Decision Tree** is the appropriate
  choice — the only one whose logic can be written into an adverse-action notice, and
  section 6 shows this costs no measurable accuracy.
- Where the screen ranks applications for a human reviewer, the **SVM** is preferable, not
  because it is more accurate but because it emits a **probability** rather than a verdict.
- The **one-rule baseline** should be kept in production as a monitoring control. If a future
  model cannot beat it, that is worth knowing before the model is trusted.

**It makes bias measurable instead of deniable.** Section 7.2 shows two things a
non-analytical process could not. First, the model reproduces the approval-rate gaps across
`Gender` and `Ethnicity` that already exist in the historical data — a model trained on past
decisions inherits past discrimination, whether or not anyone intended it, and whether or not
anyone looks.

Second, and this is the central result: **removing `Gender` and `Ethnicity` costs nothing
whatsoever.** Every metric is identical to four decimal places, not one of the 138 test
decisions flips, and the permutation test had already assigned both an importance of exactly
zero. The tree's use of `Gender` amounted to a rounding error in a handful of low-level splits;
`Ethnicity` was never used at all.

Fairness and accuracy were **not in tension here**, which is the opposite of how the trade-off
is usually assumed to run. But that could only be established by measuring it. Removing a
protected attribute is also not sufficient on its own, because proxies remain — postal area is
the classic one, which is why `ZipCode` was dropped in section 2.2 rather than merely encoded.

**It makes the error trade-off an explicit business choice.** The confusion matrix separates
the two ways a screen can be wrong, and they have different victims. A false positive is a
loan that should not have been made — the lender absorbs the loss. A false negative is a
creditworthy applicant refused credit; that cost falls on the applicant and is invisible to
the lender, because a rejected applicant never appears in the default statistics. Tuning on F1
keeps both in view, where a lender optimising accuracy alone would never see the second kind.

### 7.4 Limitations

- **690 applications is small.** Accuracy varied by roughly ±2.9 percentage points (1 SD)
  across 50 resamples — wider than every gap between the three approaches compared. Any
  single-split figure, including those in section 5, should be read with that band attached.
- **The models did not beat a one-rule baseline.** On this dataset the additional 13
  attributes are largely redundant given A9. That belongs in the headline, not a footnote.
- **The data is old and anonymised.** Income and debt are in unknown units, so no absolute
  monetary threshold can be quoted, and the attribute names are inferred rather than official.
- **Approval is not repayment.** The target records whether a human approved the application,
  not whether the applicant subsequently repaid. This model learns to imitate the
  institution's past decisions, including any mistakes in them.

---

## Conclusion

Both a Decision Tree and an SVM were built to screen credit-card applications after cleaning
67 missing values across 7 columns, dropping a proxy variable and one-hot encoding 9
categorical attributes.

On the held-out test set the SVM reached 90.6% accuracy and the Decision Tree 87.0%. Repeated
across 50 splits those figures prove split-specific: the honest averages are 85.5% and 84.5%
against 85.5% for a one-line rule. **Neither model beat a single if-statement**, and reporting
that is more useful than reporting the flattering single-split number.

**Credit history (`PriorDefault` / A9) dominates every other characteristic** — 74% of the
tree's impurity reduction, and the only variable whose removal measurably damages either
model. Credit-history score, employment tenure and income decide the borderline cases.

The models still earn their place, just not on accuracy: they output a ranked probability, the
tree's logic can be written into an adverse-action notice, and only a fitted model supports
the fairness audit. That audit gave the most useful result of the analysis — the model
inherits the demographic approval gaps in its training data, and **removing `Gender` and
`Ethnicity` costs nothing at all**. Fairness was free here, and only measurement could
establish it.
""")

code("""
from credit_approval import pipeline
print("To regenerate results.json and every figure without this narrative:")
print("    python scripts/run_analysis.py")
""")

nb = nbf.v4.new_notebook(cells=CELLS)
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12.13"},
}
out = Path(__file__).resolve().parents[1] / "notebooks" / "credit_card_approval.ipynb"
out.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, out)
print(f"wrote {out} — {len(CELLS)} cells")
