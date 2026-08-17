"""The two classifiers and the one-rule baseline they are measured against."""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from . import config
from .features import build_preprocessor

DT_GRID = {
    "model__criterion": ["gini", "entropy"],
    "model__max_depth": [2, 3, 4, 5, 6, 8, None],
    "model__min_samples_leaf": [1, 2, 5, 10, 20],
    "model__min_samples_split": [2, 10, 20],
    "model__class_weight": [None, "balanced"],
}

SVM_GRID = [
    {"model__kernel": ["rbf"], "model__C": [0.1, 1, 10, 100],
     "model__gamma": ["scale", 0.01, 0.05, 0.1], "model__class_weight": [None, "balanced"]},
    {"model__kernel": ["linear"], "model__C": [0.01, 0.1, 1, 10],
     "model__class_weight": [None, "balanced"]},
]


class OneRuleBaseline(BaseEstimator, ClassifierMixin):
    """Approve if PriorDefault (A9) is 't'. No fitting involved."""

    def fit(self, X, y=None):
        self.classes_ = np.array([0, 1])
        return self

    def predict(self, X):
        return (X["PriorDefault"] == "t").astype(int).to_numpy()


def _cv():
    return StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True,
                           random_state=config.RANDOM_STATE)


def tune_decision_tree(X, y):
    """Grid search a decision tree, scored on F1."""
    pipe = Pipeline([
        ("prep", build_preprocessor(scale=False)),
        ("model", DecisionTreeClassifier(random_state=config.RANDOM_STATE)),
    ])
    search = GridSearchCV(pipe, DT_GRID, cv=_cv(), scoring="f1", n_jobs=-1)
    search.fit(X, y)
    return search


def tune_svm(X, y):
    """Grid search an SVM, scored on F1. probability=True so ROC curves are available."""
    pipe = Pipeline([
        ("prep", build_preprocessor(scale=True)),
        ("model", SVC(probability=True, random_state=config.RANDOM_STATE)),
    ])
    search = GridSearchCV(pipe, SVM_GRID, cv=_cv(), scoring="f1", n_jobs=-1)
    search.fit(X, y)
    return search


def decision_tree_without(columns, params, X, y):
    """Refit the tuned tree with some columns removed, used for the fairness check."""
    keep = [c for c in config.FEATURES if c not in columns]
    numeric = [c for c in config.NUMERIC if c not in columns]
    categorical = [c for c in config.CATEGORICAL if c not in columns]
    clean_params = {k.replace("model__", ""): v for k, v in params.items()}
    pipe = Pipeline([
        ("prep", build_preprocessor(scale=False, numeric=numeric, categorical=categorical)),
        ("model", DecisionTreeClassifier(random_state=config.RANDOM_STATE, **clean_params)),
    ])
    return pipe.fit(X[keep], y), keep
