"""Build the handwriting master copy (v2) + a print sheet of figures to paste."""
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path("/Users/raghavkejriwal/Projects/PADV activity 1")
FIG = ROOT / "outputs" / "figures"
R = json.loads((ROOT / "outputs" / "results.json").read_text())

DS, MET, CM = R["dataset"], R["metrics"], R["confusion"]
DT, SVM = MET["Decision Tree"], MET["SVM"]
STAB = {r["Model"]: r for r in R["stability"]["table"]}
FAIR = R["fairness"]
cdt, csvm = CM["Decision Tree"], CM["SVM"]

INK = RGBColor(0x0B, 0x0B, 0x0B)
BLUE = RGBColor(0x2A, 0x78, 0xD6)
GREY = RGBColor(0x89, 0x87, 0x81)
ORANGE = RGBColor(0xC0, 0x4A, 0x1C)

WORDS = []          # collects only the text meant to be copied

# NOTE: the figure sheet (report/figures_to_paste.pdf) is built by
# scripts/build_paste_figures.py, which re-renders the charts at paste size.
# Run that script first; this one only builds the master copy.

# =====================================================================
# PART 2 — the handwriting master copy
# =====================================================================
doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Georgia"
normal.font.size = Pt(12)
normal.font.color.rgb = INK
normal.paragraph_format.space_after = Pt(9)
normal.paragraph_format.line_spacing = 1.3

for s in doc.sections:
    s.top_margin = s.bottom_margin = Inches(0.8)
    s.left_margin = s.right_margin = Inches(0.9)


def shade(cell, colour):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:fill"), colour)
    cell._tc.get_or_add_tcPr().append(el)


def instr(text, colour=BLUE):
    """A note to Raghav. NOT copied into the answer sheet."""
    t = doc.add_table(rows=1, cols=1)
    c = t.rows[0].cells[0]
    c.text = ""
    shade(c, "EAF2FD" if colour == BLUE else "FDEFE9")
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.space_before = Pt(2)
    r = p.add_run(text)
    r.font.size = Pt(9.5)
    r.italic = True
    r.font.name = "Calibri"
    r.font.color.rgb = colour
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def side(n, note=""):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(f"───────  SIDE {n}  ───────" + (f"   {note}" if note else ""))
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.name = "Calibri"
    r.font.color.rgb = GREY


def head(text):
    WORDS.extend(text.split())
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = BLUE
    return p


def body(text, bullet=False):
    WORDS.extend(text.split())
    p = doc.add_paragraph(style="List Bullet" if bullet else None)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    r.font.size = Pt(12)
    return p


def draw_table(headers, rows, caption, widths=None):
    """A table small enough to rule out by hand."""
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        shade(c, "2A78D6")
        r = c.paragraphs[0].add_run(str(h))
        r.bold = True
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        WORDS.extend(str(h).split())
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(10)
            WORDS.extend(str(v).split())
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(caption)
    r.font.size = Pt(9.5)
    r.italic = True
    r.font.color.rgb = GREY
    WORDS.extend(caption.split())
    return t


def paste(figure_no, filename, caption):
    t = doc.add_table(rows=1, cols=1)
    c = t.rows[0].cells[0]
    c.text = ""
    shade(c, "FFF8E6")
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(f"✂  PASTE FIGURE {figure_no} HERE")
    r.bold = True
    r.font.size = Pt(11)
    r.font.name = "Calibri"
    r.font.color.rgb = ORANGE
    p2 = c.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(6)
    r2 = p2.add_run(f"from figures_to_paste.pdf  ·  then write this caption underneath:\n"
                    f"“{caption}”")
    r2.font.size = Pt(9.5)
    r2.italic = True
    r2.font.name = "Calibri"
    r2.font.color.rgb = GREY
    WORDS.extend(caption.split())
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


# ------------------------------------------------------------------ cover note
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Handwriting master copy — PADV Activity 1")
r.bold = True
r.font.size = Pt(19)
r.font.color.rgb = INK

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(12)
r = p.add_run("Raghav Kejriwal · 25MCAR0037 · Predicting Credit-Card Approval")
r.font.size = Pt(11.5)
r.font.color.rgb = GREY

instr("HOW TO USE THIS SHEET.  Everything in black is what you write on your answer sheet. "
      "The blue and orange boxes are notes to you — do NOT copy them. About 1,100 words plus "
      "4 small tables, which runs to roughly 6 or 7 sides of A4 at normal handwriting size. "
      "The SIDE markers are only a pacing guide; if your handwriting runs longer or shorter, "
      "ignore them and keep going.")
instr("BEFORE YOU START.  Print the 2 pages of report/figures_to_paste.pdf at 100% scale, cut out the 5 figures along the "
      "dashed lines, and keep them next to you. Paste each one where the orange box says, and "
      "hand-write the caption underneath it. Rule the 4 tables with a scale and pencil first.",
      colour=ORANGE)

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ================================================================== SIDE 1
side(1, "title block, aim, dataset")

instr("Write the title and your details at the top of the first side, then start the aim.")

body("Predicting Credit-Card Approval")
body("Name: Raghav Kejriwal    USN: 25MCAR0037")
body("Course: Predictive Analytics and Data Visualization (25MCAAI302)")
body("Activity 1: Predictive Analytics Challenge — Question 36 (Banking)")

head("1. Aim")
body("A financial institution wants a screening system that indicates whether a credit-card "
     "application is likely to be approved, based on the applicant's characteristics. This "
     "activity cleans and explores a real application dataset, builds a Decision Tree and an "
     "SVM, evaluates both, and identifies the factors associated with approval.")

head("2. Dataset")
body("The Credit Approval dataset from the UCI Machine Learning Repository (dataset 27), "
     "donated by J. R. Quinlan. It holds 690 real credit-card applications described by 15 "
     "attributes and the approval decision.")

draw_table(["Property", "Value"],
           [["Applications", "690"],
            ["Attributes", "15 predictors + 1 target"],
            ["Approved", f"307 ({DS['approval_rate']}%)"],
            ["Denied", f"383 ({round(100 - DS['approval_rate'], 1)}%)"],
            ["Missing cells", f"{DS['missing_cells']} in {DS['rows_with_missing']} rows"]],
           "Table 1: Dataset summary.", widths=[2.4, 2.4])

body("One point must be noted. UCI changed all attribute names and values to meaningless "
     "symbols to protect confidentiality, so the raw columns are named A1 to A16. The "
     "readable names used below are the widely used community interpretation, inferred from "
     "the data rather than official.")

# ================================================================== SIDE 2
side(2, "cleaning and preprocessing")

head("3. Data Cleaning and Preprocessing")
body("Missing values are stored as the character ?. Because of this, Age and ZipCode were "
     "read as text instead of numbers, so both were converted to numeric first.")
body("ZipCode was then removed. It has 170 values in only 690 rows, so encoding it would add "
     "about 170 mostly empty columns. More importantly, postal area is a proxy for geography "
     "and therefore demographics, so keeping it would let the model repeat past geographic "
     "discrimination.")
body("Missing data affects 7 of 16 columns and 37 of 690 rows, none above 2 per cent. The "
     "rows were imputed rather than deleted, since deleting them would discard 5 per cent of "
     "the data for no gain.")

draw_table(["Column", "Method", "Filled"],
           [["Age", "Median (28.46)", "12"],
            ["Gender", "Mode (b)", "12"],
            ["Married", "Mode (u)", "6"],
            ["BankCustomer", "Mode (g)", "6"],
            ["EducationLevel", "Mode (c)", "9"],
            ["Ethnicity", "Mode (v)", "9"]],
           "Table 2: Treatment of missing values.", widths=[1.9, 2.1, 1.1])

body("For the categorical variables, the t/f flags were mapped to 1/0 and the multi-level "
     "variables such as EducationLevel were one-hot encoded, because they have no natural "
     "order and label encoding would invent one. The target was mapped to 1 for approved.")
body("Imputation and encoding were placed inside a scikit-learn pipeline so they are fitted "
     "on training data only. Fitting them before the split would leak test information into "
     "training and inflate the results.")

# ================================================================== SIDE 3
side(3, "EDA — figures 1 and 2")

head("4. Exploratory Data Analysis")
body("The outcome is close to balanced at 44.5 per cent approved, so accuracy is a meaningful "
     "metric and no resampling was needed.")

body("The strongest pattern by far is the applicant's prior credit record, attribute A9. "
     "Applicants coded t are approved 78.7 per cent of the time against only 7.0 per cent for "
     "those coded f, a gap of 71.7 percentage points.")

paste(1, "fig03_priordefault_approval.png",
      "Figure 1: Approval rate by credit record (A9). A gap of 71.7 percentage points.")

body("This attribute is named PriorDefault in the community mapping, which implies t means "
     "the applicant has defaulted. The data shows the opposite. The correct reading is that t "
     "marks a clean record and f an adverse one, so the label direction is inverted relative "
     "to its name.")

body("Income is heavily right-skewed, with a median of 5 and a maximum of 100000, so a "
     "logarithmic axis was used. Denied applicants cluster at zero income, 47.5 per cent "
     "against 36.8 per cent of approved ones. Among those who do report income, the two "
     "groups overlap heavily.")

paste(2, "fig05_income_by_approval.png",
      "Figure 2: Income by approval outcome, on a logarithmic scale.")

# ================================================================== SIDE 4
side(4, "EDA — figure 3, then models")

paste(3, "fig06_continuous_by_approval.png",
      "Figure 3: Debt, age, employment tenure and credit score by outcome.")

body("Credit score and years of employment separate the two groups clearly, so employment "
     "stability matters more than income level. Being currently employed roughly doubles the "
     "approval rate, from 24.8 to 70.8 per cent. Age overlaps almost completely.")
body("One result runs against intuition. Approved applicants carry more debt, not less, with "
     "a median of 4.46 against 2.21. Here debt indicates an established borrowing history "
     "rather than distress, so a rule written from intuition would have penalised it wrongly.")

head("5. Model Building")
body("The data was split 80:20 into 552 training and 138 test applications, stratified on the "
     "outcome. Two classifiers were built.")
body(f"Decision Tree: 420 parameter combinations searched by 5-fold cross-validation scored on "
     f"F1. The selected tree has depth {R['models']['Decision Tree']['depth']} with "
     f"{R['models']['Decision Tree']['leaves']} leaves, and splits first on A9.", bullet=True)
body("SVM: an RBF kernel with C = 1 and gamma = 0.01, selected the same way. Its numeric "
     "inputs were log-transformed and standardised, because an SVM measures distances and "
     "Income spans 0 to 100000.", bullet=True)

# ================================================================== SIDE 5
side(5, "evaluation — figure 4")

head("6. Evaluation")
body("Approved is the positive class. Precision measures how many approvals were correct, and "
     "recall how many approvable applications were caught. A false positive is a loan that "
     "should not have been granted; a false negative is a creditworthy applicant refused.")

draw_table(["Metric", "Decision Tree", "SVM"],
           [["Accuracy", f"{DT['Accuracy']:.3f}", f"{SVM['Accuracy']:.3f}"],
            ["Precision", f"{DT['Precision']:.3f}", f"{SVM['Precision']:.3f}"],
            ["Recall", f"{DT['Recall']:.3f}", f"{SVM['Recall']:.3f}"],
            ["F1-score", f"{DT['F1']:.3f}", f"{SVM['F1']:.3f}"],
            ["ROC-AUC", f"{DT['ROC-AUC']:.3f}", f"{SVM['ROC-AUC']:.3f}"]],
           "Table 3: Performance on the 138 held-out applications.",
           widths=[1.7, 1.7, 1.4])

paste(4, "fig10_confusion_matrices.png",
      "Figure 4: Confusion matrices for both models on the test set.")

body(f"The Decision Tree wrongly approved {cdt['fp']} applications and wrongly declined "
     f"{cdt['fn']}. The SVM wrongly approved {csvm['fp']} and wrongly declined {csvm['fn']}. "
     "Neither shows serious overfitting, as the train-test accuracy gap is under 0.01 for both.")

# ================================================================== SIDE 6
side(6, "baseline check, factors, conclusion")

head("7. Comparison Against a Simple Baseline")
body("Because one attribute is so dominant, both models were tested against a one-line rule: "
     "approve if A9 is t. To avoid concluding from a single lucky split, all three were "
     "compared over 50 resamples using 5-fold cross-validation repeated ten times.")

draw_table(["Approach", "Accuracy", "F1"],
           [["One-rule baseline",
             f"{STAB['One-rule baseline (A9 only)']['Accuracy'] * 100:.1f}%",
             f"{STAB['One-rule baseline (A9 only)']['F1']:.3f}"],
            ["SVM", f"{STAB['SVM']['Accuracy'] * 100:.1f}%", f"{STAB['SVM']['F1']:.3f}"],
            ["Decision Tree", f"{STAB['Decision Tree']['Accuracy'] * 100:.1f}%",
             f"{STAB['Decision Tree']['F1']:.3f}"]],
           "Table 4: Averaged over 50 resamples. Standard deviation is about 2.9 points.",
           widths=[2.1, 1.5, 1.2])

paste(5, "fig14_baseline_comparison.png",
      "Figure 5: Accuracy on one split and over 50 splits, against the one-rule baseline.")

body("Neither model beats the simple rule, and all three lie within one standard deviation of "
     "each other. On the single test split the SVM looked clearly better at 90.6 per cent, but "
     "that was sampling noise. The models remain useful because they output a probability "
     "rather than a fixed verdict, letting a lender move its threshold, and because the tree "
     "can explain a refusal.")

head("8. Major Factors and Responsible Screening")
body("Prior credit record is the dominant factor, taking 74 per cent of the tree's impurity "
     "reduction and being the only variable whose removal measurably harms either model. "
     "Credit score, employment tenure and income decide the borderline cases, while age, debt "
     "and drivers licence contribute very little.")
body(f"The dataset also contains Gender and Ethnicity, protected characteristics under the "
     f"RBI Fair Practices Code. The model reproduces the approval gaps already present in the "
     f"historical data. Removing both changed nothing: every metric stayed identical and "
     f"{FAIR['decisions_flipped']} of 138 test decisions changed. Fairness cost nothing here, "
     f"but only measurement could establish that.")
body("This is how predictive analytics supports responsible screening. It makes the decision "
     "rule inspectable, so a refusal can be explained. It makes bias measurable instead of "
     "deniable. And it turns the choice between wrongly approving and wrongly refusing into an "
     "explicit business decision.")

head("9. Conclusion")
body("A Decision Tree and an SVM were built after cleaning 67 missing values and encoding "
     "nine categorical variables. Prior credit record dominates every other characteristic. "
     "Neither model beat a one-line rule based on that single attribute, which is reported "
     "here rather than hidden; the models justify themselves through explainability and "
     "probability output rather than accuracy. Removing the two protected attributes cost "
     "nothing at all.")

instr(f"END. Word count of the copy text above: about {len(WORDS)} words.")

out = ROOT / "report" / "PADV_Activity1_Report_Handwritten_v2.docx"
doc.save(out)
print(f"saved -> {out}")
print(f"copy-text word count: {len(WORDS)}")
