"""End-to-end run: clean, explore, fit, evaluate, write results.json and every figure."""
import json

import pandas as pd
from sklearn.model_selection import train_test_split

from . import config, data, evaluate, models, plots
from .features import feature_names


def run(verbose=True):
    def log(msg):
        if verbose:
            print(msg)

    plots.apply_style()

    # ---- data
    raw = data.load_raw()
    missing = data.missing_summary(raw)
    clean, imputation = data.clean(raw)
    data.save_clean(clean)
    log(f"loaded {len(raw)} applications, {int(raw.isna().sum().sum())} missing cells")

    # ---- eda figures
    plots.missing_values(missing)
    plots.target_distribution(clean)
    _, prior_default = plots.rate_by_category(
        clean, "PriorDefault_lbl",
        "A9 splits the dataset almost in half — and almost decides the outcome",
        "PriorDefault (A9) — raw code and inferred meaning",
        "fig03_priordefault_approval.png",
        order=["f  (adverse record)", "t  (clean record)"], figsize=(7.4, 4.2))
    _, employed = plots.rate_by_category(
        clean, "Employed_lbl",
        "Being currently employed roughly doubles the approval rate",
        "Currently employed", "fig04_employment_approval.png", order=["Yes", "No"])
    plots.income(clean)
    _, continuous = plots.continuous_panels(clean)
    plots.categorical_panels(clean)
    _, corr = plots.correlation(clean)
    log("EDA figures written")

    one_rule_all = float(((clean["PriorDefault"] == "t").astype(int) == clean["Target"]).mean())

    # ---- split
    X, y = data.features_target(raw)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, stratify=y, random_state=config.RANDOM_STATE)

    # ---- models
    dt_search = models.tune_decision_tree(X_train, y_train)
    svm_search = models.tune_svm(X_train, y_train)
    dt, svm = dt_search.best_estimator_, svm_search.best_estimator_
    log(f"decision tree CV F1 {dt_search.best_score_:.4f}, SVM CV F1 {svm_search.best_score_:.4f}")

    names = feature_names(dt)
    tree_model = dt.named_steps["model"]
    plots.decision_tree(tree_model, names)

    # ---- evaluation
    results = [evaluate.score_model("Decision Tree", dt, X_train, y_train, X_test, y_test),
               evaluate.score_model("SVM", svm, X_train, y_train, X_test, y_test)]
    plots.confusion_matrices(results, len(y_test))
    plots.comparison_and_roc(results, y_test)

    baseline = models.OneRuleBaseline().fit(X_train, y_train)
    baseline_pred = baseline.predict(X_test)
    bench = evaluate.baseline_comparison(y_test, baseline_pred, results)

    candidates = {"One-rule baseline (A9 only)": models.OneRuleBaseline(),
                  "Decision Tree": dt, "SVM": svm}
    stability, raw_scores = evaluate.stability(candidates, X, y)
    plots.baseline_stability(bench, raw_scores)
    log("stability check:\n" + stability.to_string())

    # ---- importance
    gini = evaluate.gini_importance(tree_model, names)
    gini_top = gini[gini > 0].head(12)
    perm = evaluate.permutation_table({"Decision Tree": dt, "SVM": svm}, X_test, y_test)
    plots.feature_importance(gini_top, perm)

    # ---- fairness
    fair_model, keep = models.decision_tree_without(
        config.PROTECTED, dt_search.best_params_, X_train, y_train)
    fair_pred = fair_model.predict(X_test[keep])
    fairness, flipped = evaluate.fairness_check(results[0], fair_pred, y_test)

    audit = raw.loc[X_test.index].copy()
    audit["Actual"] = y_test.values
    audit["Predicted"] = results[0]["_pred"]
    plots.fairness_audit(audit)
    log(f"removing {config.PROTECTED} flipped {flipped} of {len(y_test)} decisions")

    payload = _payload(raw, missing, imputation, clean, prior_default, employed, continuous,
                       corr, X_train, X_test, dt_search, svm_search, tree_model, names,
                       results, bench, one_rule_all, y_test, baseline_pred, stability,
                       gini_top, perm, fairness, flipped, gini)

    config.RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(config.RESULTS_FILE, "w") as fh:
        json.dump(payload, fh, indent=2, default=str)
    log(f"results written to {config.RESULTS_FILE.relative_to(config.ROOT)}")
    return payload


def _payload(raw, missing, imputation, clean, prior_default, employed, continuous, corr,
             X_train, X_test, dt_search, svm_search, tree_model, names, results, bench,
             one_rule_all, y_test, baseline_pred, stability, gini_top, perm, fairness,
             flipped, gini):
    """Everything the report and slide builders read."""
    from sklearn.metrics import roc_auc_score

    zero_income = clean.groupby("ApprovalLabel")["Income"].apply(
        lambda s: (s == 0).mean() * 100).round(1)
    best = max(results, key=lambda r: r["F1"])

    return {
        "dataset": {
            "source": "UCI ML Repository, dataset 27: Credit Approval",
            "url": "https://archive.ics.uci.edu/dataset/27/credit+approval",
            "rows": int(raw.shape[0]),
            "columns": int(raw.shape[1]),
            "features_used": len(config.FEATURES),
            "duplicates": int(raw.duplicated().sum()),
            "missing_cells": int(raw.isna().sum().sum()),
            "rows_with_missing": int(raw.isna().any(axis=1).sum()),
            "approved": int((raw[config.TARGET] == "+").sum()),
            "denied": int((raw[config.TARGET] == "-").sum()),
            "approval_rate": round(float((raw[config.TARGET] == "+").mean() * 100), 1),
        },
        "missing_by_column": {k: int(v) for k, v in raw.isna().sum().items() if v > 0},
        "imputation": imputation.to_dict("records"),
        "split": {"train": int(len(X_train)), "test": int(len(X_test))},
        "eda": {
            "priordefault_rates": prior_default["Approval rate %"].to_dict(),
            "employed_rates": employed["Approval rate %"].to_dict(),
            "zero_income_share": zero_income.to_dict(),
            "continuous_summary": continuous.to_dict("records"),
            "corr_with_target": corr["Target"].drop("Target").round(3).to_dict(),
        },
        "models": {
            "Decision Tree": {
                "best_params": {k.replace("model__", ""): str(v)
                                for k, v in dt_search.best_params_.items()},
                "cv_f1": round(float(dt_search.best_score_), 4),
                "depth": int(tree_model.get_depth()),
                "leaves": int(tree_model.get_n_leaves()),
                "root_split": names[tree_model.tree_.feature[0]],
            },
            "SVM": {
                "best_params": {k.replace("model__", ""): str(v)
                                for k, v in svm_search.best_params_.items()},
                "cv_f1": round(float(svm_search.best_score_), 4),
                "support_vectors": int(
                    svm_search.best_estimator_.named_steps["model"].n_support_.sum()),
            },
        },
        "metrics": {r["Model"]: {m: round(float(r[m]), 4) for m in
                                 ["Train accuracy", "Accuracy", "Precision", "Recall",
                                  "F1", "ROC-AUC"]} for r in results},
        "confusion": {r["Model"]: evaluate.confusion_dict(r["_cm"]) for r in results},
        "best_model": best["Model"],
        "baseline": {
            "rule": "approve if PriorDefault (A9) == 't'",
            "accuracy_full_dataset": round(one_rule_all, 4),
            "accuracy_test": round(float(bench["Accuracy"].iloc[0]), 4),
            "table": bench.reset_index(names="Model").to_dict("records"),
            "roc_auc_test": round(float(roc_auc_score(y_test, baseline_pred)), 4),
        },
        "stability": {
            "protocol": f"RepeatedStratifiedKFold, {config.CV_FOLDS} folds x "
                        f"{config.CV_REPEATS} repeats",
            "table": stability.reset_index().to_dict("records"),
            "verdict": ("Neither tuned model beats the one-rule baseline; all three are "
                        "within one standard deviation of each other."),
        },
        "importance": {
            "gini_top": gini_top.round(4).to_dict(),
            "permutation": perm.to_dict("index"),
        },
        "fairness": {
            "comparison": fairness.reset_index().to_dict("records"),
            "f1_cost_of_removing_protected": round(
                float(fairness["F1"].iloc[1] - fairness["F1"].iloc[0]), 4),
            "prediction_agreement": round(1 - flipped / len(y_test), 4),
            "decisions_flipped": flipped,
            "gini_gender": round(float(gini.filter(like="Gender").sum()), 4),
            "gini_ethnicity": round(float(gini.filter(like="Ethnicity").sum()), 4),
        },
    }
