"""Preprocessing pipeline: imputation, encoding and (for the SVM) scaling."""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from . import config


def build_preprocessor(scale=False, numeric=None, categorical=None):
    """Impute and encode.

    scale=True adds log1p + standardisation for the SVM, which measures
    distances and would otherwise be dominated by Income (0 to 100000).
    The tree is scale-invariant and keeps raw values so its thresholds stay readable.
    """
    numeric = numeric or config.NUMERIC
    categorical = categorical or config.CATEGORICAL

    numeric_steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        numeric_steps += [
            ("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
            ("scale", StandardScaler()),
        ]

    categorical_steps = [
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]

    return ColumnTransformer([
        ("num", Pipeline(numeric_steps), numeric),
        ("cat", Pipeline(categorical_steps), categorical),
    ])


def feature_names(fitted_pipeline):
    """Encoded feature names with the ColumnTransformer prefixes stripped."""
    names = fitted_pipeline.named_steps["prep"].get_feature_names_out()
    return [n.split("__", 1)[1] for n in names]
