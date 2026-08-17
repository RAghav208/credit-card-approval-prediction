"""Build the Word report for PADV Activity 1 from outputs/results.json + figures."""
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path("/Users/raghavkejriwal/Projects/PADV activity 1")
FIG = ROOT / "outputs" / "figures"
R = json.loads((ROOT / "outputs" / "results.json").read_text())

INK = RGBColor(0x0B, 0x0B, 0x0B)
SECONDARY = RGBColor(0x52, 0x51, 0x4E)
MUTED = RGBColor(0x89, 0x87, 0x81)
BLUE = RGBColor(0x2A, 0x78, 0xD6)

doc = Document()

# ------------------------------------------------------------------ base styles
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.font.color.rgb = INK
normal.paragraph_format.space_after = Pt(8)
normal.paragraph_format.line_spacing = 1.15

for name, size, colour, before, after in [
    ("Heading 1", 17, BLUE, 20, 8),
    ("Heading 2", 13, INK, 14, 6),
    ("Heading 3", 11.5, SECONDARY, 11, 4),
]:
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = colour
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.keep_with_next = True

for s in doc.sections:
    s.top_margin = s.bottom_margin = Inches(0.9)
    s.left_margin = s.right_margin = Inches(0.95)


# ------------------------------------------------------------------ helpers
def para(text="", size=11, bold=False, italic=False, colour=None, align=None,
         space_after=8, style=None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        run.font.color.rgb = colour or INK
    return p


def rich(parts, size=11, align=None, space_after=8):
    """parts = [(text, {'b':True,'i':True,'c':RGBColor,'mono':True}), ...]"""
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    for text, fmt in parts:
        run = p.add_run(text)
        run.font.size = Pt(fmt.get("size", size))
        run.bold = fmt.get("b", False)
        run.italic = fmt.get("i", False)
        run.font.color.rgb = fmt.get("c", INK)
        if fmt.get("mono"):
            run.font.name = "Consolas"
            run.font.size = Pt(fmt.get("size", size) - 0.5)
    return p


def bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        r.font.size = Pt(11)
    r = p.add_run(text)
    r.font.size = Pt(11)
    return p


def shade(cell, hex_colour):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:fill"), hex_colour)
    cell._tc.get_or_add_tcPr().append(el)


def table(headers, rows, widths=None, caption=None, highlight_rows=(), font=9.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(str(h))
        r.bold = True
        r.font.size = Pt(font)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(hdr[i], "2A78D6")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(v))
            r.font.size = Pt(font)
            if ri in highlight_rows:
                r.bold = True
            if ri in highlight_rows:
                shade(cells[i], "EAF2FD")
            elif ri % 2 == 1:
                shade(cells[i], "F5F5F3")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    if caption:
        para(caption, size=8.5, italic=True, colour=MUTED,
             align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    return t


def figure(name, caption, width=6.3):
    doc.add_picture(str(FIG / name), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.space_after = Pt(3)
    para(caption, size=8.5, italic=True, colour=MUTED,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)


def pagebreak():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def pct(x):
    return f"{x * 100:.1f}%"


# shorthand for the numbers
DS, MET, CM = R["dataset"], R["metrics"], R["confusion"]
DT, SVM = MET["Decision Tree"], MET["SVM"]
STAB = {r["Model"]: r for r in R["stability"]["table"]}
BASE = R["baseline"]
FAIR = R["fairness"]

# ================================================================== COVER
for _ in range(4):
    para(space_after=0)
para("Predicting Credit-Card Approval", size=27, bold=True, colour=BLUE,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("A Predictive Screening System for Credit-Card Applications",
     size=13.5, colour=SECONDARY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=26)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
pf = p.paragraph_format
pf.space_after = Pt(30)
bd = OxmlElement("w:pBdr")
btm = OxmlElement("w:bottom")
btm.set(qn("w:val"), "single")
btm.set(qn("w:sz"), "6")
btm.set(qn("w:color"), "2A78D6")
bd.append(btm)
p._p.get_or_add_pPr().append(bd)

cover = [
    ("Course", "Predictive Analytics and Data Visualization (25MCAAI302)"),
    ("Assessment", "CA1 — Predictive Analytics Challenge (15 marks)"),
    ("Question", "36 — Banking: Predicting Credit Card Approval"),
    ("Programme", "MCA (AIML), Semester III"),
    ("Name", "Raghav Kejriwal"),
    ("USN", "25MCAR0037"),
    ("Faculty", "Prof. Rahul Pawar"),
    ("Dataset", "UCI Machine Learning Repository — Credit Approval (dataset 27)"),
]
t = doc.add_table(rows=0, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in cover:
    cells = t.add_row().cells
    cells[0].width, cells[1].width = Inches(1.5), Inches(4.4)
    r = cells[0].paragraphs[0].add_run(k)
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = SECONDARY
    r2 = cells[1].paragraphs[0].add_run(v)
    r2.font.size = Pt(10.5)

para(space_after=30)
para("Deliverables: executed Jupyter notebook, this report, and a presentation deck.",
     size=9.5, italic=True, colour=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER)
pagebreak()

# ================================================================== 1
doc.add_heading("1 · Introduction and Problem Statement", level=1)
para("A financial institution wants a predictive screening system that indicates whether a "
     "credit-card application is likely to be approved, based on the characteristics of the "
     "applicant. Such a system has two uses. It can triage a queue of applications so that "
     "human reviewers spend their time on the genuinely marginal cases, and it can make the "
     "institution's own decision criteria explicit and therefore auditable.")
para("This report builds that system on a real credit-card application dataset and, just as "
     "importantly, tests how much it is actually worth. The work covers data cleaning and "
     "preprocessing, exploratory analysis of the characteristics associated with approval, "
     "two classification models (a Decision Tree and a Support Vector Machine), a full "
     "evaluation against accuracy, precision, recall, F1-score and the confusion matrix, and "
     "a discussion of what predictive analytics contributes to responsible credit screening.")

doc.add_heading("1.1 Summary of findings", level=2)
para("Three results are worth stating at the outset, because two of them are negative and "
     "the report is organised around them.")
bullet("dominates the dataset. A single attribute — the applicant's prior credit record — "
       "separates a 78.7% approval rate from a 7.0% one. It accounts for 74% of the decision "
       "tree's total impurity reduction.", bold_prefix="One attribute ")
bullet(f"Across 50 resamples the Decision Tree averages "
       f"{pct(STAB['Decision Tree']['Accuracy'])} accuracy and the SVM "
       f"{pct(STAB['SVM']['Accuracy'])}, against {pct(STAB['One-rule baseline (A9 only)']['Accuracy'])} "
       "for a one-line rule that simply approves every applicant with a clean credit record. "
       "The models are not better than the rule; they are different from it in ways that matter, "
       "but accuracy is not one of them.",
       bold_prefix="Neither model beats a single if-statement. ")
bullet("Removing Gender and Ethnicity from the feature set changes nothing at all — every "
       "metric is identical and not one of the 138 test decisions flips. Fairness was available "
       "here at zero cost, but only measurement could establish that.",
       bold_prefix="Fairness was free. ")

# ================================================================== 2
doc.add_heading("2 · Dataset Description", level=1)
para(f"The analysis uses the Credit Approval dataset from the UCI Machine Learning "
     f"Repository (dataset 27), donated by J. R. Quinlan and used in his work on the C4.5 "
     f"decision-tree algorithm. It contains {DS['rows']} real credit-card applications "
     f"described by 15 applicant attributes plus the approval decision.")

table(["Property", "Value"],
      [["Applications (rows)", DS["rows"]],
       ["Attributes", f"15 predictors + 1 target"],
       ["Approved", f"{DS['approved']} ({DS['approval_rate']}%)"],
       ["Denied", f"{DS['denied']} ({round(100 - DS['approval_rate'], 1)}%)"],
       ["Duplicate rows", DS["duplicates"]],
       ["Missing cells", f"{DS['missing_cells']} across {len(R['missing_by_column'])} columns"],
       ["Rows with missing data", f"{DS['rows_with_missing']} ({DS['rows_with_missing'] / DS['rows'] * 100:.1f}%)"],
       ["Predictors used for modelling", DS["features_used"]]],
      widths=[2.6, 3.6], caption="Table 1 — Dataset at a glance.")

doc.add_heading("2.1 A caveat about the attribute names", level=2)
para("The UCI documentation states plainly that all attribute names and values were changed "
     "to meaningless symbols to protect confidentiality. The raw file therefore ships with "
     "columns named A1 to A16, not Income or Age.")
para("The names used throughout this report come from the community interpretation of the "
     "dataset that is widely used in published tutorials. That interpretation is inferred from "
     "the structure and value ranges of the data — it is not part of the official UCI release. "
     "It is documented here rather than presented as fact. The analysis is unaffected either "
     "way, because the models are fitted on the values rather than on the labels; the names "
     "simply make the findings readable.")

table(["UCI code", "Name used here", "Type", "Note"],
      [["A1", "Gender", "categorical", "2 levels — protected attribute"],
       ["A2", "Age", "continuous", "Applicant age in years"],
       ["A3", "Debt", "continuous", "Outstanding debt"],
       ["A4", "Married", "categorical", "3 levels; read as housing status by some sources"],
       ["A5", "BankCustomer", "categorical", "3 levels; moves in lockstep with A4"],
       ["A6", "EducationLevel", "categorical", "14 levels — highest cardinality"],
       ["A7", "Ethnicity", "categorical", "9 levels — protected attribute"],
       ["A8", "YearsEmployed", "continuous", "Years in current employment"],
       ["A9", "PriorDefault", "categorical", "t / f — the dominant predictor"],
       ["A10", "Employed", "categorical", "t / f — currently employed"],
       ["A11", "CreditScore", "continuous", "Integer 0–67, credit-history intensity"],
       ["A12", "DriversLicense", "categorical", "t / f"],
       ["A13", "Citizen", "categorical", "3 levels"],
       ["A14", "ZipCode", "continuous", "Postal area — dropped, see §3.1"],
       ["A15", "Income", "continuous", "Applicant income"],
       ["A16", "Approved", "target", "+ approved, − denied"]],
      widths=[0.85, 1.55, 1.15, 2.75],
      caption="Table 2 — Mapping from the anonymised UCI codes to the names used in this report.",
      font=8.5)

pagebreak()

# ================================================================== 3
doc.add_heading("3 · Data Cleaning and Preprocessing", level=1)

doc.add_heading("3.1 Data-type correction and the removal of ZipCode", level=2)
para("Missing values are encoded in the source file as the literal string \"?\". A "
     "consequence easy to miss is that Age and ZipCode therefore load as text columns rather "
     "than numbers. Left uncorrected, every numeric summary and every model would silently "
     "treat age as a category, so both are coerced to numeric before anything else happens.")
para("ZipCode is then dropped entirely, for two reasons. Statistically it has 170 distinct "
     "values across 690 rows, so one-hot encoding it would add roughly 170 columns in which "
     "almost every level is represented by a handful of applications — the model would "
     "memorise postal areas rather than learn about applicants. Substantively, postal area is "
     "a well-known proxy for geography and therefore for demographics. A model that learns "
     "\"applications from this area are declined\" can reproduce historic geographic "
     "discrimination without ever seeing a protected attribute directly. The removal is a "
     "modelling decision and a responsible-screening decision at once.")

doc.add_heading("3.2 Treatment of missing values", level=2)
para(f"Missing data affects {len(R['missing_by_column'])} of 16 columns and "
     f"{DS['rows_with_missing']} of {DS['rows']} rows. No column is more than 2% incomplete.")
figure("fig01_missing_values.png",
       "Figure 1 — Missing values are confined to seven columns, none above 2% of rows.", 5.5)
para("Two consequences follow from that shape. Dropping the affected rows would discard 5% "
     "of an already small dataset — including 5% of the approvals — for no real gain. And with "
     "so few values to fill, the choice of imputation method cannot move the results much, "
     "which is exactly the situation in which a simple, explainable method beats a clever one.")

imp = R["imputation"]
table(["Column", "Method", "Fill value", "Values filled"],
      [[r["Column"], r["Method"], r["Fill value"], r["Values filled"]] for r in imp],
      widths=[1.7, 1.2, 1.6, 1.6],
      caption="Table 3 — Imputation applied. Median for the numeric column, mode for categorical ones.")

para("Median is used for Age because it is not dragged by the small number of applicants in "
     "their seventies and eighties, and because it returns a plausible age rather than a "
     "fractional artefact. Mode is used for the categorical columns because, at under 1.7% "
     "missing each, the most frequent level is the lowest-variance guess available.")

doc.add_heading("3.3 Treatment of categorical variables", level=2)
bullet("(PriorDefault, Employed, DriversLicense) map t/f to 1/0.", bold_prefix="Binary flags ")
bullet("(Married, BankCustomer, EducationLevel, Ethnicity, Citizen, Gender) are one-hot "
       "encoded. They carry no natural ordering — education level \"q\" is not more than "
       "\"c\" — so label-encoding them would invent an order the data does not contain and "
       "allow the model to read meaning into it.",
       bold_prefix="Multi-level nominal variables ")
bullet("maps +/− to 1/0, making \"approved\" the positive class so that precision and recall "
       "read the way a credit officer would expect.", bold_prefix="The target ")

doc.add_heading("3.4 Why imputation is performed twice", level=2)
para("Imputation appears twice in the notebook, deliberately. For the exploratory analysis it "
     "is applied up front to the whole dataset, so that the charts describe one complete, "
     "consistent table. For modelling it is placed inside the scikit-learn pipeline, so that "
     "it is fitted on the training fold only.")
para("The distinction matters. Imputing before splitting would let information from the test "
     "set leak into the training data through the medians and modes, quietly inflating every "
     "score that follows. All metrics reported in this document come from the pipeline version.")

pagebreak()

# ================================================================== 4
doc.add_heading("4 · Exploratory Data Analysis", level=1)
para(f"The outcome is close to balanced — {DS['approved']} approvals against {DS['denied']} "
     f"denials, a ratio of {DS['denied'] / DS['approved']:.2f} to 1. This matters for the "
     "evaluation strategy: accuracy is a meaningful headline metric on a balanced problem, and "
     "no resampling or class rebalancing is required.")

doc.add_heading("4.1 Credit record — and a label that needed checking", level=2)
para("This variable deserves care, because the community name attached to it is misleading "
     "about its direction. The name \"PriorDefault\" implies that t means the applicant has a "
     "prior default. The data says the opposite: applicants coded t are approved 78.7% of the "
     "time, and applicants coded f only 7.0% of the time.")
rich([("If t genuinely meant \"has defaulted\", this dataset would be claiming that "
       "defaulters are approved eleven times more often than non-defaulters. The reasonable "
       "reading is that ", {}),
      ("t marks a clean credit record and f marks an adverse one", {"b": True}),
      (" — the label's polarity is simply inverted relative to its name. Because UCI "
       "anonymised the values as well as the names, this cannot be confirmed from the source "
       "documentation, so the charts carry the raw codes alongside the inferred meaning "
       "rather than a bare Yes/No that would assert more than is known.", {})])
figure("fig03_priordefault_approval.png",
       "Figure 2 — A 71.7 percentage-point gap on a variable that splits the applications almost evenly.", 5.4)
para(f"Whatever A9 records, its magnitude is not in doubt: a rule as crude as \"approve if "
     f"A9 = t\" classifies {pct(BASE['accuracy_full_dataset'])} of the dataset correctly on "
     f"its own. Section 7 holds both models against that baseline.")

doc.add_heading("4.2 Employment, income, debt and age", level=2)
figure("fig04_employment_approval.png",
       "Figure 3 — Being currently employed roughly doubles the approval rate.", 5.2)
figure("fig05_income_by_approval.png",
       "Figure 4 — Income is severely right-skewed, so a symmetric-log axis is used. "
       "Denied applicants cluster at zero income; among earners the distributions overlap.", 6.3)
para(f"{R['eda']['zero_income_share']['Denied']}% of denied applicants report zero income "
     f"against {R['eda']['zero_income_share']['Approved']}% of approved ones. The signal in "
     "income lies mostly in whether an applicant reports any at all, rather than in how much.")
figure("fig06_continuous_by_approval.png",
       "Figure 5 — Four continuous characteristics by outcome. Credit score and employment "
       "tenure separate the groups clearly; age and debt overlap heavily.", 6.3)

cs = {r["Variable"]: r for r in R["eda"]["continuous_summary"]}
table(["Variable", "Median (approved)", "Median (denied)", "Mean (approved)", "Mean (denied)"],
      [[k, v["Median (approved)"], v["Median (denied)"], v["Mean (approved)"], v["Mean (denied)"]]
       for k, v in cs.items()],
      widths=[1.85, 1.15, 1.1, 1.1, 1.05],
      caption="Table 4 — Continuous characteristics by outcome.")

rich([("Debt runs counter to intuition.", {"b": True}),
      (f" The approved group carries more debt, not less — a median of "
       f"{cs['Outstanding debt']['Median (approved)']} against "
       f"{cs['Outstanding debt']['Median (denied)']}. In this dataset debt reads as evidence of "
       "an established borrowing history rather than of financial distress. A screening policy "
       "written from intuition would very likely have penalised it.", {})])

doc.add_heading("4.3 Categorical characteristics and correlations", level=2)
figure("fig07_categorical_approval_rates.png",
       "Figure 6 — Approval rate across four categorical characteristics, restricted to levels "
       "with at least ten applications. The dashed line is the 44.5% overall rate.", 6.3)
figure("fig08_correlation_heatmap.png",
       "Figure 7 — Spearman correlation. The strongest numeric associations with approval are "
       "credit score and employment tenure; nothing between predictors is large enough to "
       "destabilise the models.", 5.3)

corr = R["eda"]["corr_with_target"]
table(["Characteristic", "Spearman ρ with approval"],
      [[k, f"{v:+.3f}"] for k, v in sorted(corr.items(), key=lambda kv: -abs(kv[1]))],
      widths=[3.0, 2.4], caption="Table 5 — Numeric characteristics ranked by association with approval.")

pagebreak()

# ================================================================== 5
doc.add_heading("5 · Methodology", level=1)
para(f"The data is split 80/20 into {R['split']['train']} training and {R['split']['test']} "
     "test applications, stratified on the outcome so that both carry the same 44.5% approval "
     "rate. Without stratification a 138-row test set could drift several percentage points "
     "off the true balance by chance alone and make the metrics hard to trust. The split "
     "happens before any imputation, scaling or encoding is fitted.")

doc.add_heading("5.1 Preprocessing pipelines", level=2)
para("Both models sit behind a scikit-learn ColumnTransformer that imputes, encodes and — for "
     "the SVM — rescales. Because these steps live inside the pipeline, they are refitted from "
     "scratch inside every cross-validation fold, which is what makes the reported scores "
     "honest rather than optimistic.")
para("The two models receive deliberately different numeric preprocessing. The decision tree "
     "is scale-invariant and reads better with raw thresholds, so it gets unscaled values — a "
     "split reported as \"Income ≤ 228\" is directly interpretable. The SVM measures distances "
     "between points, so leaving Income on a 0–100,000 scale beside a 0–28 Debt column would "
     "let income dominate the kernel for purely arithmetic reasons; its numeric features are "
     "therefore log-compressed and standardised.")

doc.add_heading("5.2 Model selection", level=2)
para("Hyperparameters for both models are tuned by 5-fold cross-validation on the training set "
     "only, scored on F1 rather than accuracy so that the search balances catching approvable "
     "applicants against wrongly approving risky ones.")

dtm, svmm = R["models"]["Decision Tree"], R["models"]["SVM"]
table(["", "Decision Tree", "SVM"],
      [["Search space", "420 combinations", "40 combinations"],
       ["Best CV F1", dtm["cv_f1"], svmm["cv_f1"]],
       ["Selected parameters",
        ", ".join(f"{k}={v}" for k, v in dtm["best_params"].items()),
        ", ".join(f"{k}={v}" for k, v in svmm["best_params"].items())],
       ["Model size", f"depth {dtm['depth']}, {dtm['leaves']} leaves",
        f"{svmm['support_vectors']} support vectors"],
       ["Root split / basis", dtm["root_split"], "RBF kernel over 46 encoded features"]],
      widths=[1.35, 2.45, 2.4],
      caption="Table 6 — Model selection results.", font=8.5)

doc.add_heading("5.3 The fitted decision tree", level=2)
figure("fig09_decision_tree.png",
       f"Figure 8 — Top two levels of the fitted depth-{dtm['depth']} tree. The root split falls "
       "on the prior-credit-record flag, exactly as the exploratory analysis predicted.", 6.3)
para("The root split places 52.5% of training applications on a branch that is 80.8% approved, "
     "and the remainder on one that is 89.8% denied. Below the root the tree falls back on "
     "credit score, income, debt and employment tenure to separate the harder cases. This "
     "structure is the model's own answer to the question of what matters most, and it agrees "
     "with the exploratory finding rather than contradicting it.")

pagebreak()

# ================================================================== 6
doc.add_heading("6 · Evaluation", level=1)
doc.add_heading("6.1 What each metric means for a credit screen", level=2)
para("With approved as the positive class:")
bullet("share of all applications decided correctly. Trustworthy here only because the "
       "classes are near-balanced.", bold_prefix="Accuracy — ")
bullet("of the applications the model approves, how many should have been approved. Low "
       "precision means approving applicants who should have been declined — the lender's "
       "credit-loss exposure.", bold_prefix="Precision — ")
bullet("of the applications that should have been approved, how many the model catches. Low "
       "recall means turning away creditworthy applicants — lost revenue for the lender, and a "
       "denied customer who deserved credit.", bold_prefix="Recall — ")
bullet("the harmonic mean of the two, used as the tuning objective because both errors are "
       "costly.", bold_prefix="F1-score — ")
bullet("ranking quality across every possible decision threshold, independent of the 0.5 "
       "cut-off.", bold_prefix="ROC-AUC — ")

doc.add_heading("6.2 Results on the held-out test set", level=2)
table(["Metric", "Decision Tree", "SVM"],
      [["Accuracy", f"{DT['Accuracy']:.4f}", f"{SVM['Accuracy']:.4f}"],
       ["Precision", f"{DT['Precision']:.4f}", f"{SVM['Precision']:.4f}"],
       ["Recall", f"{DT['Recall']:.4f}", f"{SVM['Recall']:.4f}"],
       ["F1-score", f"{DT['F1']:.4f}", f"{SVM['F1']:.4f}"],
       ["ROC-AUC", f"{DT['ROC-AUC']:.4f}", f"{SVM['ROC-AUC']:.4f}"],
       ["Training accuracy", f"{DT['Train accuracy']:.4f}", f"{SVM['Train accuracy']:.4f}"],
       ["Train − test gap", f"{DT['Train accuracy'] - DT['Accuracy']:+.4f}",
        f"{SVM['Train accuracy'] - SVM['Accuracy']:+.4f}"]],
      widths=[2.0, 1.7, 1.7],
      caption="Table 7 — Performance on the 138 held-out applications.")
para(f"Neither model shows meaningful overfitting: the gap between training and test accuracy "
     f"is {DT['Train accuracy'] - DT['Accuracy']:+.3f} for the tree and "
     f"{SVM['Train accuracy'] - SVM['Accuracy']:+.3f} for the SVM.")

figure("fig10_confusion_matrices.png",
       "Figure 9 — Confusion matrices. The two error types are separated because they have "
       "different victims.", 6.3)

cdt, csvm = CM["Decision Tree"], CM["SVM"]
table(["Outcome", "Meaning for the lender", "Decision Tree", "SVM"],
      [["True positive", "Correctly approved", cdt["tp"], csvm["tp"]],
       ["True negative", "Correctly declined", cdt["tn"], csvm["tn"]],
       ["False positive", "Wrongly approved — credit-loss exposure", cdt["fp"], csvm["fp"]],
       ["False negative", "Wrongly declined — creditworthy applicant refused", cdt["fn"], csvm["fn"]]],
      widths=[1.15, 2.85, 1.05, 1.05],
      caption="Table 8 — Confusion-matrix breakdown.", font=9)

figure("fig11_model_comparison_roc.png",
       "Figure 10 — Metric comparison and ROC curves. Both models rank applications far better "
       "than chance.", 6.3)

pagebreak()

# ================================================================== 7
doc.add_heading("7 · Are the Models Earning Their Complexity?", level=1)
para("Section 4.1 established that a single rule — approve the applicant if the credit-record "
     "flag is clean — classifies most of the dataset correctly. An honest evaluation has to ask "
     "whether the tuned models beat that, and the comparison must be made on the same held-out "
     "applications rather than against a whole-dataset figure.")
para("A single 138-row test set is also a thin basis for ranking three approaches, so the "
     "comparison is repeated over 50 splits (5-fold cross-validation, repeated ten times). The "
     "tuned hyperparameters are reused, which gives the two models a slight optimistic bias — "
     "that only strengthens the comparison if the baseline still holds up.")

figure("fig14_baseline_comparison.png",
       "Figure 11 — Left: one 138-row split, the figure a naive report would quote. "
       "Right: the distribution across 50 splits.", 6.3)

sb = STAB
table(["Approach", "Mean accuracy", "SD", "Mean F1", "SD"],
      [["One-rule baseline (credit record only)",
        pct(sb["One-rule baseline (A9 only)"]["Accuracy"]),
        f"{sb['One-rule baseline (A9 only)']['Accuracy SD'] * 100:.2f}",
        f"{sb['One-rule baseline (A9 only)']['F1']:.4f}",
        f"{sb['One-rule baseline (A9 only)']['F1 SD']:.4f}"],
       ["Decision Tree", pct(sb["Decision Tree"]["Accuracy"]),
        f"{sb['Decision Tree']['Accuracy SD'] * 100:.2f}",
        f"{sb['Decision Tree']['F1']:.4f}", f"{sb['Decision Tree']['F1 SD']:.4f}"],
       ["SVM", pct(sb["SVM"]["Accuracy"]), f"{sb['SVM']['Accuracy SD'] * 100:.2f}",
        f"{sb['SVM']['F1']:.4f}", f"{sb['SVM']['F1 SD']:.4f}"]],
      widths=[2.5, 1.15, 0.75, 0.95, 0.85],
      caption="Table 9 — Averaged over 50 resamples (5-fold cross-validation × 10 repeats).")

rich([("This is the most important result in the report, and it is a negative one. ", {"b": True}),
      (f"Averaged over 50 splits the one-rule baseline scores "
       f"{pct(sb['One-rule baseline (A9 only)']['Accuracy'])}, the SVM {pct(sb['SVM']['Accuracy'])} "
       f"and the Decision Tree {pct(sb['Decision Tree']['Accuracy'])}. The standard deviations "
       "are all near 2.9 percentage points — several times larger than the gaps between the "
       "three. Neither tuned model beats a single if-statement on this dataset, and the "
       "Decision Tree is marginally worse than one.", {})])

para(f"The left-hand panel of Figure 11 shows why the check was necessary. On the single split "
     f"used in Section 6 the baseline scored {pct(BASE['accuracy_test'])} and the tree "
     f"{pct(DT['Accuracy'])}; a report quoting only those numbers would have drawn confident "
     "conclusions from what is visibly split-to-split noise.")

doc.add_heading("7.1 What this does and does not mean", level=2)
para("It does not mean the modelling was wasted, and it does not mean the other attributes are "
     "meaningless — Section 4 showed several are clearly associated with approval. It means "
     "they are largely redundant given the credit-record flag: applicants with a clean record "
     "are mostly approved anyway, so knowing their income or employment tenure in addition "
     "rarely changes the decision.")
para("What the models still provide over the rule is real, and it is not accuracy:")
bullet("The rule offers one operating point, take it or leave it. The models "
       f"output a probability (ROC-AUC {DT['ROC-AUC']:.3f} and {SVM['ROC-AUC']:.3f} against "
       f"{BASE['roc_auc_test']:.3f} for the rule), so a lender can move the threshold to suit "
       "its risk appetite — approving more marginal applicants in a growth phase, fewer in a "
       "downturn — without rebuilding anything.",
       bold_prefix="A ranked score instead of a fixed verdict. ")
bullet("That the credit-record flag dominates, and by how much, is not visible "
       "without building the models and testing them against the baseline.",
       bold_prefix="The finding itself. ")
bullet("which the rule cannot support at all.",
       bold_prefix="The fairness audit in Section 9, ")

pagebreak()

# ================================================================== 8
doc.add_heading("8 · Major Factors Associated with Approval", level=1)
para("Two importance measures are used, because they answer different questions. Gini "
     "importance reports how much each encoded feature reduced impurity inside the tree. "
     "Permutation importance shuffles one original column and measures how far test F1 falls — "
     "it is model-agnostic, so it gives the SVM a ranking it does not otherwise have, and it "
     "reports on applicant characteristics rather than on one-hot fragments.")

figure("fig12_feature_importance.png",
       "Figure 12 — Gini importance within the tree (left) and permutation importance for both "
       "models by original characteristic (right).", 6.3)

gini = R["importance"]["gini_top"]
table(["Feature", "Gini importance", "Share of total"],
      [[k, f"{v:.4f}", f"{v * 100:.1f}%"] for k, v in list(gini.items())[:6]],
      widths=[2.4, 1.6, 1.5],
      caption="Table 10 — The six features carrying almost all of the tree's decision logic.")

para("The two measures tell subtly different stories, and the difference is itself the finding. "
     "Within the tree's structure the credit-record flag accounts for 74% of all impurity "
     "reduction, with credit score, debt, income and employment tenure sharing almost all of "
     "the remainder. At the margin, however, only the credit-record flag matters at all: "
     "shuffling it costs roughly 0.38 F1 for both models, while shuffling any other single "
     "column changes test F1 by less than 0.01, and several are slightly negative — "
     "indistinguishable from noise.")
para("The two results are consistent, and Section 7 explains why. The credit-record flag alone "
     "already decides most applications. The other variables are genuinely used, but only to "
     "resolve borderline cases, and there are few enough of those that the aggregate score "
     "barely moves whether they are present, absent or shuffled.")

doc.add_heading("8.1 The ranked answer", level=2)
para("Stated for a credit officer rather than a statistician:")
bullet("is the gatekeeper. Nothing else comes close.", bold_prefix="Prior credit record ")
bullet("is the strongest continuous predictor among the remainder.", bold_prefix="Credit score ")
bullet("matters more than income level — stability beats magnitude.", bold_prefix="Employment tenure ")
bullet("matters chiefly at the bottom of its range: reporting no income is associated with "
       "denial, while differences among earners matter much less.", bold_prefix="Income ")
bullet("contribute very little, and debt runs mildly against intuition.",
       bold_prefix="Age, debt and drivers licence ")

pagebreak()

# ================================================================== 9
doc.add_heading("9 · Responsible Credit Screening", level=1)
doc.add_heading("9.1 The protected-attribute problem", level=2)
para("This dataset contains Gender and Ethnicity. In a real lending context these are "
     "protected characteristics: in India the RBI's Fair Practices Code for lenders, and "
     "internationally instruments such as the US Equal Credit Opportunity Act, prohibit their "
     "use in credit decisions. They are present here because this is a 1980s research dataset, "
     "and the honest response is to test the question rather than quietly leave them in the "
     "feature matrix.")

figure("fig13_fairness_audit.png",
       "Figure 13 — Actual against model-predicted approval rates by protected attribute. The "
       "model reproduces the disparities present in its training data.", 6.3)

table(["Model", "Accuracy", "Precision", "Recall", "F1"],
      [[r["Model"].replace("Decision Tree — ", ""), f"{r['Accuracy']:.4f}",
        f"{r['Precision']:.4f}", f"{r['Recall']:.4f}", f"{r['F1']:.4f}"]
       for r in FAIR["comparison"]],
      widths=[2.4, 0.95, 0.95, 0.9, 0.9],
      caption="Table 11 — Decision Tree with and without the two protected attributes.")

rich([("Removing Gender and Ethnicity costs nothing whatsoever. ", {"b": True}),
      (f"Accuracy, precision, recall and F1 are identical to four decimal places, "
       f"{int(FAIR['decisions_flipped'])} of the 138 test decisions flip, and the permutation "
       "test in Section 8 had already assigned both attributes an importance of exactly zero. "
       f"The tree's use of Gender amounted to a Gini contribution of {FAIR['gini_gender']:.4f} "
       "across a handful of low-level splits; Ethnicity was never used at all.", {})])

para("The wider point is that fairness and accuracy were not in tension here, which is the "
     "opposite of how the trade-off is usually assumed to run. But that could only be "
     "established by measuring it. An institution that declined to test the question would "
     "have had no way to know whether it was giving up accuracy for fairness or, as here, "
     "giving up nothing at all.")
para("Removing a protected attribute is not sufficient on its own, because proxies for it "
     "remain in the data. Postal area is the classic example, which is why ZipCode was dropped "
     "in Section 3.1 rather than merely encoded.")

doc.add_heading("9.2 How predictive analytics supports responsible screening", level=2)
rich([("It makes the decision rule inspectable. ", {"b": True}),
      ("A human credit officer's reasoning cannot be audited retrospectively. A fitted tree "
       "can be printed. Section 8 turned \"what drives approval\" into a measured answer "
       "rather than an opinion, and that is what makes a truthful adverse-action notice "
       "possible — the tree's exported rules are, quite literally, the set of reasons the "
       "model would give.", {})])
rich([("It makes bias measurable instead of deniable. ", {"b": True}),
      ("A model trained on past decisions inherits past discrimination, whether or not anyone "
       "intended it and whether or not anyone looks. Figure 13 shows the inheritance happening; "
       "Table 11 shows what it costs to stop it.", {})])
rich([("It makes the error trade-off an explicit business choice. ", {"b": True}),
      ("The confusion matrix separates the two ways a screen can be wrong, and they have "
       "different victims. A false positive is a loan that should not have been made — the "
       "lender absorbs the loss. A false negative is a creditworthy applicant refused credit; "
       "that cost falls on the applicant and is invisible to the lender, because a rejected "
       "applicant never appears in the default statistics. Tuning on F1 keeps both in view, "
       "where a lender optimising accuracy alone would never see the second kind at all.", {})])

doc.add_heading("9.3 Which model should be deployed", level=2)
para("Section 7 removes accuracy as a basis for the choice, because across 50 resamples there "
     "is no reliable accuracy difference to choose on. The decision should instead follow from "
     "what the model has to do:")
bullet("the Decision Tree is the appropriate choice. It is the "
       "only one of the three whose logic can be written into an adverse-action notice, and "
       "Section 7 shows this costs no measurable accuracy.",
       bold_prefix="Where a declined applicant must be given reasons, ")
bullet("the SVM is preferable — not because it is more "
       "accurate, but because it emits a probability rather than a verdict, letting the "
       "institution set and move its own approval threshold.",
       bold_prefix="Where the screen ranks applications for a human reviewer, ")
bullet("If a future model cannot "
       "beat it, that is worth knowing before the model is trusted.",
       bold_prefix="The one-rule baseline should be retained in production as a monitoring control. ")

# ================================================================== 10
doc.add_heading("10 · Limitations", level=1)
bullet(f"Accuracy varied by roughly ±2.9 "
       "percentage points (one standard deviation) across 50 resamples — wider than every gap "
       "between the three approaches compared. Any single-split figure quoted from this "
       "dataset, including those in Section 6, should be read with that band attached.",
       bold_prefix=f"{DS['rows']} applications is a small dataset. ")
bullet("On this data the additional thirteen "
       "attributes are largely redundant given the credit-record flag. This belongs in the "
       "headline rather than in a footnote.",
       bold_prefix="The models did not beat a one-rule baseline. ")
bullet("Income and debt are in unknown units, so no absolute "
       "monetary threshold can be quoted from this analysis, and the attribute names are an "
       "inferred community interpretation rather than an official one.",
       bold_prefix="The data is old and anonymised. ")
bullet("The target records whether a human approved the "
       "application, not whether the applicant subsequently repaid. This model learns to "
       "imitate the institution's past decisions, including any mistakes in them. A production "
       "system would need validating against realised default outcomes before it could "
       "reasonably be called responsible.",
       bold_prefix="Approval is not repayment. ")

# ================================================================== 11
doc.add_heading("11 · Conclusion", level=1)
para(f"A Decision Tree and a Support Vector Machine were built to screen credit-card "
     f"applications from the UCI Credit Approval dataset, after correcting two mistyped "
     f"columns, imputing {DS['missing_cells']} missing values across "
     f"{len(R['missing_by_column'])} columns, dropping a proxy variable and one-hot encoding "
     f"nine categorical attributes.")
para(f"On the held-out test set the SVM reached {pct(SVM['Accuracy'])} accuracy and the "
     f"Decision Tree {pct(DT['Accuracy'])}. Repeated across 50 splits, however, those figures "
     f"prove split-specific: the honest averages are {pct(sb['SVM']['Accuracy'])} and "
     f"{pct(sb['Decision Tree']['Accuracy'])} against "
     f"{pct(sb['One-rule baseline (A9 only)']['Accuracy'])} for a one-line rule. Neither model "
     "beat a single if-statement, and reporting that is more useful than reporting the "
     "flattering single-split number.")
para("The reason is that prior credit record dominates every other characteristic, taking 74% "
     "of the tree's impurity reduction and being the only variable whose removal measurably "
     "damages either model. Credit score, employment tenure and income decide the borderline "
     "cases the gate does not settle on its own. Two findings run against intuition: approved "
     "applicants carry more debt rather than less, and income matters mainly through whether "
     "an applicant reports any at all.")
para("The models still earn their place, though not on accuracy. They output a ranked "
     "probability where the rule offers one fixed operating point; the tree's logic can be "
     "written into an adverse-action notice; and only a fitted model supports the fairness "
     "audit. That audit produced the most useful result of the analysis: the model inherits "
     "the demographic approval gaps in its training data, and removing Gender and Ethnicity "
     "costs nothing at all. Fairness was free here — and only measurement could establish it, "
     "which is the strongest argument in this report for screening credit analytically rather "
     "than by judgement.")

# ================================================================== refs
doc.add_heading("References", level=1)
for i, ref in enumerate([
    "Quinlan, J. R. (1987). Simplifying decision trees. International Journal of "
    "Man-Machine Studies, 27(3), 221–234.",
    "Quinlan, J. R. (1992). C4.5: Programs for Machine Learning. Morgan Kaufmann.",
    "UCI Machine Learning Repository. Credit Approval Data Set (dataset 27). "
    "https://archive.ics.uci.edu/dataset/27/credit+approval",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. "
    "Journal of Machine Learning Research, 12, 2825–2830.",
    "Bari, A., Chaouchi, M., & Jung, T. (2016). Predictive Analytics For Dummies "
    "(2nd ed.). Wiley.",
    "Lantz, B. (2019). Machine Learning with R (3rd ed.). Packt Publishing.",
    "Reserve Bank of India. Master Direction — Fair Practices Code for Lenders.",
], start=1):
    p = para(f"[{i}]  {ref}", size=10, space_after=6)
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.35)

out = ROOT / "report" / "PADV_Activity1_Report.docx"
doc.save(out)
print(f"saved -> {out}")
