"""Metrics, the baseline comparison and the repeated-split stability check."""
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate

from . import config


def score_model(name, model, X_train, y_train, X_test, y_test):
    """Test-set metrics, plus the training accuracy for an overfitting check."""
    pred_train = model.predict(X_train)
    pred_test = model.predict(X_test)
    proba = model.predict_proba(X_test)[:, 1]
    return {
        "Model": name,
        "Train accuracy": accuracy_score(y_train, pred_train),
        "Accuracy": accuracy_score(y_test, pred_test),
        "Precision": precision_score(y_test, pred_test),
        "Recall": recall_score(y_test, pred_test),
        "F1": f1_score(y_test, pred_test),
        "ROC-AUC": roc_auc_score(y_test, proba),
        "_cm": confusion_matrix(y_test, pred_test),
        "_pred": pred_test,
        "_proba": proba,
    }


def metrics_frame(results):
    rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in results]
    return pd.DataFrame(rows).set_index("Model").round(4)


def confusion_dict(cm):
    tn, fp, fn, tp = cm.ravel()
    return {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}


def baseline_comparison(y_test, baseline_pred, results):
    """The one-rule baseline against both models on the same test split."""
    rows = {
        "One-rule baseline (A9 only)": baseline_pred,
        "Decision Tree": results[0]["_pred"],
        "SVM": results[1]["_pred"],
    }
    frame = pd.DataFrame({
        "Accuracy": [accuracy_score(y_test, p) for p in rows.values()],
        "Precision": [precision_score(y_test, p) for p in rows.values()],
        "Recall": [recall_score(y_test, p) for p in rows.values()],
        "F1": [f1_score(y_test, p) for p in rows.values()],
    }, index=list(rows)).round(4)
    frame["Accuracy gain vs baseline"] = (frame["Accuracy"] - frame["Accuracy"].iloc[0]).round(4)
    return frame


def stability(candidates, X, y):
    """Repeated cross-validation, because one 138-row split ranks three models unreliably."""
    cv = RepeatedStratifiedKFold(n_splits=config.CV_FOLDS, n_repeats=config.CV_REPEATS,
                                 random_state=config.RANDOM_STATE)
    rows, raw = [], {}
    for name, estimator in candidates.items():
        scores = cross_validate(estimator, X, y, cv=cv, scoring=["accuracy", "f1"], n_jobs=-1)
        raw[name] = scores
        rows.append({
            "Model": name,
            "Accuracy": scores["test_accuracy"].mean(),
            "Accuracy SD": scores["test_accuracy"].std(),
            "F1": scores["test_f1"].mean(),
            "F1 SD": scores["test_f1"].std(),
        })
    return pd.DataFrame(rows).set_index("Model").round(4), raw


def permutation_table(models, X_test, y_test):
    """Permutation importance per original column, so the SVM gets a ranking too."""
    out = {}
    for name, model in models.items():
        result = permutation_importance(model, X_test, y_test, n_repeats=30,
                                        random_state=config.RANDOM_STATE,
                                        scoring="f1", n_jobs=-1)
        out[name] = pd.Series(result.importances_mean, index=config.FEATURES)
    frame = pd.DataFrame(out)
    frame["Mean"] = frame.mean(axis=1)
    return frame.sort_values("Mean", ascending=False).round(4)


def gini_importance(tree_model, names):
    return pd.Series(tree_model.feature_importances_, index=names).sort_values(ascending=False)


def fairness_check(full_result, fair_pred, y_test):
    """What removing the protected attributes actually costs."""
    row = {
        "Accuracy": accuracy_score(y_test, fair_pred),
        "Precision": precision_score(y_test, fair_pred),
        "Recall": recall_score(y_test, fair_pred),
        "F1": f1_score(y_test, fair_pred),
    }
    frame = pd.DataFrame([
        {"Model": "Decision Tree — all features",
         **{m: full_result[m] for m in row}},
        {"Model": "Decision Tree — Gender & Ethnicity removed", **row},
    ]).set_index("Model").round(4)
    frame["Change in F1"] = (frame["F1"] - frame["F1"].iloc[0]).round(4)
    flipped = int((fair_pred != full_result["_pred"]).sum())
    return frame, flipped
