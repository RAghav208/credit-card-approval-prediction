"""Loading and cleaning the UCI Credit Approval data."""
import pandas as pd

from . import config


def load_raw():
    """Read crx.data. Missing values are '?', which also makes Age and ZipCode load as text."""
    df = pd.read_csv(config.RAW_FILE, header=None, names=config.COLUMNS, na_values="?")
    for col in ["Age", "ZipCode"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def missing_summary(df):
    """Per-column missing counts, only for columns that have any."""
    summary = pd.DataFrame({
        "Missing": df.isna().sum(),
        "% of rows": (df.isna().mean() * 100).round(2),
        "Unique values": df.nunique(),
        "Dtype": df.dtypes.astype(str),
    })
    return summary[summary["Missing"] > 0].sort_values("Missing", ascending=False)


def clean(df):
    """Drop ZipCode, impute, and add the label columns used by the charts.

    This imputation is for exploration only. Modelling imputes inside the
    pipeline so nothing is fitted on the test fold.
    """
    out = df.drop(columns=config.DROPPED).copy()
    log = []

    for col in config.NUMERIC:
        if out[col].isna().any():
            value = out[col].median()
            n = int(out[col].isna().sum())
            out[col] = out[col].fillna(value)
            log.append((col, "median", round(float(value), 2), n))

    for col in config.CATEGORICAL:
        if out[col].isna().any():
            value = out[col].mode()[0]
            n = int(out[col].isna().sum())
            out[col] = out[col].fillna(value)
            log.append((col, "mode", value, n))

    out["ApprovalLabel"] = out[config.TARGET].map({"+": "Approved", "-": "Denied"})
    out["Target"] = (out[config.TARGET] == config.POSITIVE).astype(int)
    out["PriorDefault_lbl"] = out["PriorDefault"].map(config.PRIOR_DEFAULT_LABELS)
    for col in ["Employed", "DriversLicense"]:
        out[col + "_lbl"] = out[col].map({"t": "Yes", "f": "No"})

    imputation = pd.DataFrame(log, columns=["Column", "Method", "Fill value", "Values filled"])
    return out, imputation


def features_target(df):
    """Model inputs, taken from the raw frame so the pipeline does the imputing."""
    X = df.drop(columns=config.DROPPED)[config.FEATURES].copy()
    y = (df[config.TARGET] == config.POSITIVE).astype(int)
    return X, y


def approval_rate(df, column, min_count=1):
    """Approval rate and application count for each level of a column."""
    table = (df.groupby(column, observed=True)
               .agg(Applications=("Target", "size"), Approved=("Target", "sum")))
    table["Approval rate %"] = (table["Approved"] / table["Applications"] * 100).round(1)
    return table[table["Applications"] >= min_count].sort_values("Approval rate %", ascending=False)


def save_clean(df):
    config.PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.PROCESSED_FILE, index=False)
    return config.PROCESSED_FILE
