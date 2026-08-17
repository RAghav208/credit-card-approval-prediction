"""Build the PowerPoint deck for PADV Activity 1."""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path("/Users/raghavkejriwal/Projects/PADV activity 1")
FIG = ROOT / "outputs" / "figures"
R = json.loads((ROOT / "outputs" / "results.json").read_text())

DS, MET, CM = R["dataset"], R["metrics"], R["confusion"]
DT, SVM = MET["Decision Tree"], MET["SVM"]
STAB = {r["Model"]: r for r in R["stability"]["table"]}
BASE, FAIR = R["baseline"], R["fairness"]

SURFACE = RGBColor(0xFC, 0xFC, 0xFB)
INK = RGBColor(0x0B, 0x0B, 0x0B)
SECONDARY = RGBColor(0x52, 0x51, 0x4E)
MUTED = RGBColor(0x89, 0x87, 0x81)
BLUE = RGBColor(0x2A, 0x78, 0xD6)
ORANGE = RGBColor(0xEB, 0x68, 0x34)
GRIDC = RGBColor(0xE1, 0xE0, 0xD9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Calibri"
W, H = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
BLANK = prs.slide_layouts[6]


def slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = SURFACE
    return s


def textbox(s, left, top, width, height, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tf


def setp(p, text, size=18, bold=False, colour=INK, space_after=6, italic=False,
         align=None, space_before=0):
    p.text = ""
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = colour
    r.font.name = FONT
    p.space_after = Pt(space_after)
    p.space_before = Pt(space_before)
    if align is not None:
        p.alignment = align
    return p


def heading(s, title, kicker=None):
    """Slide title with a blue rule beneath it."""
    top = Inches(0.45)
    if kicker:
        tf = textbox(s, Inches(0.62), Inches(0.34), Inches(11.5), Inches(0.32))
        setp(tf.paragraphs[0], kicker.upper(), size=11.5, bold=True, colour=BLUE, space_after=0)
        top = Inches(0.68)
    tf = textbox(s, Inches(0.62), top, Inches(12.1), Inches(0.75))
    setp(tf.paragraphs[0], title, size=29, bold=True, colour=INK, space_after=0)
    line = s.shapes.add_shape(1, Inches(0.65), top + Inches(0.72), Inches(1.5), Pt(3))
    line.fill.solid()
    line.fill.fore_color.rgb = BLUE
    line.line.fill.background()
    line.shadow.inherit = False
    return top + Inches(0.95)


def bullets(s, items, left=Inches(0.65), top=Inches(1.9), width=Inches(12.0),
            height=Inches(4.9), size=17, gap=13):
    tf = textbox(s, left, top, width, height)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if isinstance(item, tuple):
            lead, rest = item
            p.text = ""
            r1 = p.add_run(); r1.text = lead
            r1.font.size = Pt(size); r1.font.bold = True
            r1.font.color.rgb = INK; r1.font.name = FONT
            r2 = p.add_run(); r2.text = rest
            r2.font.size = Pt(size); r2.font.color.rgb = SECONDARY; r2.font.name = FONT
            p.space_after = Pt(gap)
        else:
            setp(p, item, size=size, colour=SECONDARY, space_after=gap)
    return tf


def picture(s, name, left, top, max_w, max_h):
    """Insert a figure scaled to fit inside the given box, centred."""
    w, h = Image.open(FIG / name).size
    scale = min(max_w / w, max_h / h)
    pw, ph = int(w * scale), int(h * scale)
    return s.shapes.add_picture(str(FIG / name), int(left + (max_w - pw) / 2),
                                int(top + (max_h - ph) / 2), pw, ph)


def caption(s, text, top, left=Inches(0.65), width=Inches(12.0)):
    tf = textbox(s, left, top, width, Inches(0.4))
    setp(tf.paragraphs[0], text, size=12, italic=True, colour=MUTED,
         align=PP_ALIGN.CENTER, space_after=0)


def statcards(s, cards, top=Inches(2.0), height=Inches(1.85), left=Inches(0.65),
              total_w=Inches(12.0), gap=Inches(0.28)):
    n = len(cards)
    cw = int((total_w - gap * (n - 1)) / n)
    for i, (value, label, colour) in enumerate(cards):
        x = int(left + i * (cw + gap))
        box = s.shapes.add_shape(5, x, top, cw, height)
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = GRIDC
        box.line.width = Pt(1)
        box.shadow.inherit = False
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.12)
        setp(tf.paragraphs[0], value, size=34, bold=True, colour=colour,
             align=PP_ALIGN.CENTER, space_after=2)
        setp(tf.add_paragraph(), label, size=12.5, colour=SECONDARY,
             align=PP_ALIGN.CENTER, space_after=0)


def callout(s, text, top, height=Inches(1.0), colour=BLUE, size=17,
            left=Inches(0.65), width=Inches(12.0), bold=True):
    box = s.shapes.add_shape(5, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0xEA, 0xF2, 0xFD) if colour == BLUE else RGBColor(0xFD, 0xEF, 0xE9)
    box.line.fill.background()
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.3)
    setp(tf.paragraphs[0], text, size=size, bold=bold, colour=INK, space_after=0)


def footer(s, n):
    tf = textbox(s, Inches(11.9), Inches(6.95), Inches(0.85), Inches(0.35),
                 align=PP_ALIGN.RIGHT)
    setp(tf.paragraphs[0], str(n), size=11, colour=MUTED, align=PP_ALIGN.RIGHT, space_after=0)


def pct(x):
    return f"{x * 100:.1f}%"


# ================================================================== 1 title
s = slide()
bar = s.shapes.add_shape(1, 0, 0, Inches(0.22), H)
bar.fill.solid(); bar.fill.fore_color.rgb = BLUE
bar.line.fill.background(); bar.shadow.inherit = False

tf = textbox(s, Inches(1.0), Inches(1.85), Inches(11.2), Inches(1.4))
setp(tf.paragraphs[0], "Predicting Credit-Card Approval", size=48, bold=True,
     colour=INK, space_after=6)
setp(tf.add_paragraph(), "A predictive screening system for credit-card applications",
     size=20, colour=SECONDARY, space_after=0)

tf = textbox(s, Inches(1.0), Inches(3.75), Inches(11.2), Inches(0.5))
setp(tf.paragraphs[0],
     "Decision Tree vs SVM  ·  UCI Credit Approval dataset  ·  690 applications",
     size=15, colour=BLUE, space_after=0)

tf = textbox(s, Inches(1.0), Inches(5.05), Inches(11.2), Inches(1.8))
for i, (k, v) in enumerate([
    ("Raghav Kejriwal", "  ·  25MCAR0037"),
    ("Predictive Analytics and Data Visualization", "  ·  25MCAAI302  ·  MCA (AIML) Sem III"),
    ("CA1 — Predictive Analytics Challenge", "  ·  Question 36, Banking"),
    ("Faculty", "  ·  Prof. Rahul Pawar"),
]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.text = ""
    r1 = p.add_run(); r1.text = k
    r1.font.size = Pt(14); r1.font.bold = True; r1.font.color.rgb = INK; r1.font.name = FONT
    r2 = p.add_run(); r2.text = v
    r2.font.size = Pt(14); r2.font.color.rgb = MUTED; r2.font.name = FONT
    p.space_after = Pt(5)

# ================================================================== 2 problem
s = slide()
y = heading(s, "The problem, and what I set out to test", kicker="Objective")
bullets(s, [
    ("Scenario.  ", "A financial institution wants a screening system that flags whether a "
                    "credit-card application is likely to be approved, from applicant characteristics."),
    ("Why it matters.  ", "A screen triages the queue so reviewers spend time on genuinely "
                          "marginal cases — and makes the institution's own criteria explicit "
                          "and auditable."),
    ("The build.  ", "Clean and preprocess → explore → fit a Decision Tree and an SVM → "
                     "evaluate on accuracy, precision, recall, F1 and the confusion matrix."),
    ("The extra question.  ", "Is the model actually better than the obvious simple rule? "
                              "Most reports never ask. This one does, and the answer changed "
                              "the conclusion."),
], top=y, size=17.5, gap=17)
footer(s, 2)

# ================================================================== 3 dataset
s = slide()
y = heading(s, "The dataset", kicker="Data")
statcards(s, [
    (str(DS["rows"]), "credit-card applications", BLUE),
    ("15", "applicant attributes", BLUE),
    (f"{DS['approval_rate']}%", "approved — near balanced", BLUE),
    (str(DS["missing_cells"]), f"missing cells in {DS['rows_with_missing']} rows", ORANGE),
], top=y + Inches(0.05))
bullets(s, [
    ("Source.  ", "UCI Machine Learning Repository, dataset 27 — real applications donated "
                  "by J. R. Quinlan, of C4.5 fame."),
    ("A caveat I kept in the report.  ",
     "UCI anonymised the data: \"all attribute names and values have been changed to "
     "meaningless symbols\". The raw columns are A1–A16, not Income and Age."),
    ("So the readable names (Income, Age, PriorDefault…) are the widely-used community "
     "interpretation — inferred from value ranges, not official. Documented as such rather "
     "than presented as fact."),
], top=y + Inches(2.15), height=Inches(2.45), size=16.5, gap=13)
footer(s, 3)

# ================================================================== 4 cleaning
s = slide()
y = heading(s, "Cleaning: three decisions that mattered", kicker="Preprocessing")
picture(s, "fig01_missing_values.png", Inches(7.0), y + Inches(0.15),
        Inches(5.75), Inches(3.9))
bullets(s, [
    ("Missing values were disguised.  ", "Encoded as \"?\", so Age and ZipCode silently "
     "loaded as text. Coerced to numeric first — otherwise every model treats age as a category."),
    ("Imputed, not dropped.  ", "37 rows (5%) have gaps, none above 2% per column. Dropping "
     "them would discard 5% of the approvals for no gain. Median for numeric, mode for categorical."),
    ("ZipCode removed on purpose.  ", "170 levels in 690 rows — but also a proxy for geography "
     "and therefore demographics. Keeping it lets a model relearn redlining without ever seeing "
     "a protected attribute."),
], top=y + Inches(0.15), width=Inches(6.1), size=15.5, gap=14)
callout(s, "Imputation runs twice — once for EDA, once inside the pipeline. Fitting it before "
           "the split would leak test data into training through the medians.",
        top=Inches(5.45), height=Inches(0.95), size=15)
footer(s, 4)

# ================================================================== 5 EDA dominant
s = slide()
y = heading(s, "One attribute decides almost everything", kicker="EDA · finding 1")
picture(s, "fig03_priordefault_approval.png", Inches(0.65), y, Inches(6.4), Inches(4.4))
bullets(s, [
    ("A 71.7 point gap.  ", "Applicants coded t are approved 78.7% of the time; those coded "
                            "f, just 7.0% — on a variable that splits the data almost evenly."),
    ("The label's direction is wrong.  ", "It is named \"PriorDefault\", implying t = has "
     "defaulted. But that would mean defaulters are approved 11× more often than non-defaulters."),
    ("So t marks a clean record, not an adverse one.  ",
     "The polarity is inverted relative to the name. UCI anonymised the values too, so this "
     "can't be confirmed from source — the charts carry raw codes plus the inferred meaning."),
], left=Inches(7.3), top=y + Inches(0.1), width=Inches(5.4), size=15, gap=14)
footer(s, 5)

# ================================================================== 6 EDA rest
s = slide()
y = heading(s, "What else is associated with approval", kicker="EDA · finding 2")
picture(s, "fig06_continuous_by_approval.png", Inches(0.65), y, Inches(6.5), Inches(4.5))
bullets(s, [
    ("Credit score and employment tenure  ", "separate the two groups clearly. Stability "
                                             "beats magnitude."),
    ("Income matters at the bottom, not across the range.  ",
     f"{R['eda']['zero_income_share']['Denied']}% of denied applicants report zero income vs "
     f"{R['eda']['zero_income_share']['Approved']}% of approved. Among earners the "
     "distributions overlap."),
    ("Employment roughly doubles the approval rate  ", "— 70.8% employed vs 24.8% not."),
], left=Inches(7.4), top=y + Inches(0.1), width=Inches(5.3), size=15, gap=14)
callout(s, "Counter-intuitive: approved applicants carry MORE debt (median 4.46 vs 2.21). "
           "Here debt reads as an established borrowing history, not distress — a policy "
           "written from intuition would have penalised it.",
        top=Inches(5.85), height=Inches(1.05), colour=ORANGE, size=15)
footer(s, 6)

# ================================================================== 7 models
s = slide()
y = heading(s, "Two models, tuned the same way", kicker="Methodology")
picture(s, "fig09_decision_tree.png", Inches(0.65), y + Inches(0.05), Inches(7.3), Inches(4.2))
caption(s, "Top two levels of the fitted tree — the root split lands on the credit-record flag.",
        Inches(5.35), left=Inches(0.65), width=Inches(7.3))
bullets(s, [
    ("80/20 stratified split  ", "— fitted on 552, judged on 138 held-out applications."),
    ("All preprocessing inside the pipeline  ", "— imputation, one-hot encoding and scaling "
     "refit in every CV fold, so no test data leaks into training."),
    ("Decision Tree  ", "— 420 parameter combinations, 5-fold CV, scored on F1. Unscaled inputs "
     "so thresholds stay readable."),
    ("SVM  ", "— 40 combinations, RBF kernel. Its numeric inputs are log-compressed and "
              "standardised, because it measures distances and Income spans 0–100,000."),
], left=Inches(8.2), top=y + Inches(0.1), width=Inches(4.5), size=14.5, gap=13)
footer(s, 7)

# ================================================================== 8 results
s = slide()
y = heading(s, "Results on the held-out test set", kicker="Evaluation")
picture(s, "fig10_confusion_matrices.png", Inches(0.65), y, Inches(12.0), Inches(3.5))
rows = [
    ("", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"),
    ("Decision Tree", f"{DT['Accuracy']:.3f}", f"{DT['Precision']:.3f}",
     f"{DT['Recall']:.3f}", f"{DT['F1']:.3f}", f"{DT['ROC-AUC']:.3f}"),
    ("SVM", f"{SVM['Accuracy']:.3f}", f"{SVM['Precision']:.3f}",
     f"{SVM['Recall']:.3f}", f"{SVM['F1']:.3f}", f"{SVM['ROC-AUC']:.3f}"),
]
tbl_shape = s.shapes.add_table(3, 6, Inches(0.65), Inches(5.35), Inches(12.0), Inches(1.25))
tbl = tbl_shape.table
tbl.columns[0].width = Inches(2.8)
for c in range(1, 6):
    tbl.columns[c].width = Inches(1.84)
for ri, row in enumerate(rows):
    for ci, val in enumerate(row):
        cell = tbl.cell(ri, ci)
        cell.text = ""
        cell.fill.solid()
        cell.fill.fore_color.rgb = BLUE if ri == 0 else (WHITE if ri == 1 else RGBColor(0xF5, 0xF5, 0xF3))
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if ci else PP_ALIGN.LEFT
        r = p.add_run(); r.text = val
        r.font.size = Pt(14)
        r.font.bold = ri == 0 or ci == 0
        r.font.color.rgb = WHITE if ri == 0 else INK
        r.font.name = FONT
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
footer(s, 8)

# ================================================================== 9 baseline
s = slide()
y = heading(s, "But does either model beat a single if-statement?", kicker="The check most reports skip")
picture(s, "fig14_baseline_comparison.png", Inches(0.65), y, Inches(12.0), Inches(3.5))
statcards(s, [
    (pct(STAB["One-rule baseline (A9 only)"]["Accuracy"]), "One rule: approve if record is clean", MUTED),
    (pct(STAB["SVM"]["Accuracy"]), "SVM", ORANGE),
    (pct(STAB["Decision Tree"]["Accuracy"]), "Decision Tree", BLUE),
    ("±2.9", "points SD across 50 splits", SECONDARY),
], top=Inches(5.1), height=Inches(1.5))
callout(s, "No. Averaged over 50 resamples all three are within one standard deviation — "
           "and the Decision Tree is slightly worse than the rule.",
        top=Inches(6.75), height=Inches(0.62), colour=ORANGE, size=15)
footer(s, 9)

# ================================================================== 10 what it means
s = slide()
y = heading(s, "What that does — and does not — mean", kicker="Interpretation")
bullets(s, [
    ("It does not mean the modelling was wasted.  ",
     "The other attributes are genuinely associated with approval — they are just redundant "
     "once the credit record is known. Clean-record applicants are mostly approved anyway."),
    ("A ranked score instead of a fixed verdict.  ",
     f"The rule gives one operating point. The models give a probability (ROC-AUC "
     f"{DT['ROC-AUC']:.2f} and {SVM['ROC-AUC']:.2f}), so a lender can move its threshold with "
     "its risk appetite without rebuilding anything."),
    ("The finding itself.  ", "That one attribute dominates, and by how much, is invisible "
                              "without building the models and testing them against a baseline."),
    ("The fairness audit,  ", "which the rule cannot support at all."),
], top=y + Inches(0.05), size=16.5, gap=15)
callout(s, "Reporting \"87% accurate\" and stopping there would have been misleading. "
           "The baseline comparison is what makes the number meaningful.",
        top=Inches(5.9), height=Inches(0.85), size=16)
footer(s, 10)

# ================================================================== 11 factors
s = slide()
y = heading(s, "The major factors associated with approval", kicker="Findings")
picture(s, "fig12_feature_importance.png", Inches(0.65), y, Inches(12.0), Inches(3.9))
bullets(s, [
    ("Prior credit record is the gatekeeper  ", "— 74% of the tree's impurity reduction, and "
     "the only variable whose removal measurably hurts either model (≈0.38 F1)."),
    ("Everything else decides the borderline cases  ",
     "— credit score, then employment tenure, then income. Shuffling any single one of them "
     "changes test F1 by less than 0.01."),
], top=Inches(5.35), height=Inches(1.85), size=16, gap=12)
footer(s, 11)

# ================================================================== 12 fairness
s = slide()
y = heading(s, "Responsible screening: fairness was free", kicker="The result worth carrying forward")
picture(s, "fig13_fairness_audit.png", Inches(0.65), y, Inches(7.0), Inches(4.0))
bullets(s, [
    ("The data contains Gender and Ethnicity.  ",
     "Protected characteristics under the RBI Fair Practices Code and the US ECOA. Present "
     "because this is a 1980s research dataset."),
    ("The model inherits the historic gaps.  ",
     "Trained on past decisions, it reproduces past discrimination — whether or not anyone "
     "intended it, and whether or not anyone looks."),
    ("Removing them costs nothing.  ",
     f"Every metric identical to 4 decimals. {FAIR['decisions_flipped']} of 138 decisions "
     "flipped. Ethnicity was never used at all."),
], left=Inches(7.9), top=y, width=Inches(4.8), size=14.5, gap=13)
callout(s, "Fairness and accuracy were not in tension here — the opposite of the usual "
           "assumption. Only measurement could establish that.",
        top=Inches(5.9), height=Inches(0.8), size=16)
footer(s, 12)

# ================================================================== 13 deployment
s = slide()
y = heading(s, "So which model should be deployed?", kicker="Recommendation")
bullets(s, [
    ("Not on accuracy — there is no reliable difference to choose on.  ",
     "The choice should follow from what the model has to do."),
    ("Where a declined applicant is owed a reason → Decision Tree.  ",
     "The only one whose logic can be written into an adverse-action notice — and it costs no "
     "measurable accuracy."),
    ("Where the screen ranks for a human reviewer → SVM.  ",
     "Not more accurate, but it emits a probability rather than a verdict, so the institution "
     "sets and moves its own threshold."),
    ("Keep the one-rule baseline in production as a monitoring control.  ",
     "If a future model can't beat it, that is worth knowing before the model is trusted."),
], top=y + Inches(0.05), size=16.5, gap=15)
callout(s, "Predictive analytics supports responsible screening by making the rule inspectable, "
           "the bias measurable, and the error trade-off an explicit business choice.",
        top=Inches(5.85), height=Inches(0.9), size=16)
footer(s, 13)

# ================================================================== 14 conclusion
s = slide()
y = heading(s, "Conclusion", kicker="Summary")
bullets(s, [
    ("Prior credit record dominates.  ", "74% of the tree's decision logic; a 71.7-point "
                                         "approval gap on its own."),
    ("Neither model beat a one-rule baseline.  ",
     f"{pct(STAB['SVM']['Accuracy'])} and {pct(STAB['Decision Tree']['Accuracy'])} against "
     f"{pct(STAB['One-rule baseline (A9 only)']['Accuracy'])}, across 50 resamples. Reported "
     "rather than buried."),
    ("Two findings ran against intuition.  ", "Approved applicants carry more debt, not less; "
     "income matters through whether any is reported, not how much."),
    ("Removing Gender and Ethnicity cost nothing at all.  ",
     "Fairness was free — but only measurement could establish it."),
    ("Biggest limitation.  ", "690 applications, ±2.9 points of sampling noise, and approval "
     "is not repayment — the target records what a human decided, not who repaid."),
], top=y + Inches(0.05), size=16, gap=14)
footer(s, 14)

# ================================================================== 15 thanks
s = slide()
bar = s.shapes.add_shape(1, 0, 0, Inches(0.22), H)
bar.fill.solid(); bar.fill.fore_color.rgb = BLUE
bar.line.fill.background(); bar.shadow.inherit = False
tf = textbox(s, Inches(1.0), Inches(2.9), Inches(11.2), Inches(1.6))
setp(tf.paragraphs[0], "Thank you", size=44, bold=True, colour=INK, space_after=10)
setp(tf.add_paragraph(),
     "Notebook, report and figures — Raghav Kejriwal · 25MCAR0037",
     size=17, colour=SECONDARY, space_after=4)
setp(tf.add_paragraph(),
     "Dataset: UCI Machine Learning Repository, Credit Approval (dataset 27)",
     size=14, colour=MUTED, space_after=0)

out = ROOT / "presentation" / "PADV_Activity1_Slides.pptx"
prs.save(out)
print(f"saved -> {out}  ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")
