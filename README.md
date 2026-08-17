# Predicting Credit-Card Approval

Predicting whether a credit-card application is approved, using a Decision Tree and an SVM
on the UCI Credit Approval dataset — and then checking whether either model is actually
worth using.

**Raghav Kejriwal · 25MCAR0037**
Predictive Analytics and Data Visualization (25MCAAI302) · MCA (AIML), Semester III
Activity 1 — Predictive Analytics Challenge, Question 36 (Banking)

---

## Results

Two findings are negative, and the project is organised around them.

**1. One attribute decides almost everything.** The applicant's prior credit record (`A9`)
separates a 78.7% approval rate from a 7.0% one, and accounts for 74% of the decision
tree's total impurity reduction. It is the only variable whose removal measurably hurts
either model.

**2. Neither model beats a single `if` statement.** Averaged over 50 resamples:

| Approach | Accuracy | SD | F1 |
|---|---|---|---|
| One-rule baseline (`approve if A9 = t`) | **85.5%** | 2.9 | 0.851 |
| SVM | 85.5% | 2.8 | 0.850 |
| Decision Tree | 84.5% | 3.2 | 0.831 |

All three sit within one standard deviation of each other. On a single 80/20 split the SVM
looked clearly better at 90.6% — that was sampling noise, which is exactly why the repeated
comparison exists. The models still earn their place, but on ranked probabilities
(ROC-AUC ≈ 0.95), on explainability, and on supporting the fairness audit — not on accuracy.

**3. Fairness was free.** The dataset carries `Gender` and `Ethnicity`. The model reproduces
the approval-rate gaps already present in the historical data. Removing both attributes
changes every metric by zero to four decimal places and flips **0 of 138** test decisions.
That is the opposite of how the fairness/accuracy trade-off is usually assumed to run — and
only measurement could establish it.

### Two data-quality catches

- **`PriorDefault` has inverted polarity.** The community name implies `t` = has defaulted,
  but applicants coded `t` are approved 78.7% of the time. `t` marks a *clean* record.
- **`Age` and `ZipCode` load as text**, because missing values are encoded as `?`.
- **`ZipCode` is dropped deliberately** — 170 levels in 690 rows, and it proxies for
  geography and therefore demographics.

## Layout

```
src/credit_approval/     the analysis, as importable modules
  config.py              paths, column groups, colours, random state
  data.py                loading, missing-value audit, cleaning
  features.py            imputation + encoding pipeline (scaled variant for the SVM)
  models.py              tuned Decision Tree, tuned SVM, one-rule baseline
  evaluate.py            metrics, baseline comparison, repeated-split stability, importance
  plots.py               all 14 figures
  pipeline.py            end-to-end run

scripts/
  run_analysis.py        regenerate every figure and outputs/results.json
  build_notebook.py      generate the narrative notebook
  build_report.py        Word report
  build_slides.py        PowerPoint deck
  build_handwritten.py   condensed master copy for the handwritten submission
  build_paste_figures.py the 5 figures re-rendered at print size

notebooks/               the narrative, importing from the package
data/raw/                crx.data and crx.names, unmodified from UCI
```

Generated artefacts are not committed. `outputs/` (figures and `results.json`), `report/`
and `presentation/` are all rebuilt from source by the scripts above — run `run_analysis.py`
first, since every document builder reads `outputs/results.json`.

The notebook imports from `src/` rather than repeating the logic, so there is one source of
truth, and no number in the report or slides is typed in by hand. The committed notebook
keeps its executed outputs, so the figures and results are visible on GitHub without running
anything.

## Running it

```bash
python3 -m venv .venv && .venv/bin/pip install -e . -r requirements.txt
```

```bash
.venv/bin/python scripts/run_analysis.py
```

That writes all 14 figures and `outputs/results.json` in about 3 minutes; the repeated
cross-validation is the slow part. Results are deterministic — `random_state=42` throughout.

To rebuild the notebook with its narrative and outputs:

```bash
.venv/bin/jupyter nbconvert --to notebook --execute --inplace notebooks/credit_card_approval.ipynb
```

To rebuild the report and slide deck (needs `pip install -e ".[docs]"`):

```bash
.venv/bin/python scripts/build_report.py && .venv/bin/python scripts/build_slides.py
```

## Method

- 80/20 stratified split, made **before** anything is fitted
- Imputation, one-hot encoding and scaling live inside the scikit-learn pipeline, so they
  are refitted per CV fold and nothing leaks from test into training
- Decision Tree: 420 parameter combinations, 5-fold CV, scored on F1; unscaled inputs so
  its thresholds stay readable
- SVM: RBF kernel, log-compressed and standardised numerics, since it measures distances
  and `Income` spans 0 to 100,000
- Evaluated on accuracy, precision, recall, F1, confusion matrix and ROC-AUC, then against
  the one-rule baseline over 50 resamples

## Data

UCI Machine Learning Repository, dataset 27 — *Credit Approval*.
<https://archive.ics.uci.edu/dataset/27/credit+approval>

690 applications, 15 attributes plus the approval decision, 44.5% approved. UCI changed all
attribute names and values to meaningless symbols (`A1`–`A16`) to protect confidentiality.
The readable column names used here are the widely-used community interpretation — inferred
from the data, not official — and the report says so rather than presenting them as fact.

## Licence

MIT
