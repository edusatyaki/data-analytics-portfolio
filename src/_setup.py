import json, warnings
from pathlib import Path
from urllib.parse import quote
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

%matplotlib inline
%config InlineBackend.print_figure_kwargs = {"facecolor": "white", "bbox_inches": "tight"}
warnings.filterwarnings("ignore")
BLUE, GREY, RED, INK, ORANGE, GREEN = "#0673F9", "#B2B9C7", "#D22D3A", "#16191D", "#D17300", "#007A51"
sns.set_theme(style="white", rc={"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#ECEEF2", "axes.edgecolor": "#B2B9C7", "axes.titlelocation": "left", "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.titlepad": 12, "axes.labelsize": 10, "figure.dpi": 90, "axes.axisbelow": True})
pd.set_option("display.max_columns", 60, "display.width", 160)

REPO = "https://raw.githubusercontent.com/edusatyaki/DataAnalyticsProjrectIdeas/main/"

def src(rel):
    """Local copy of the data repo if there is one, otherwise the public GitHub file."""
    for up in ("../../..", "../..", ".."):
        p = Path(up) / "DataAnalyticsProjrectIdeas" / rel
        if p.exists():
            return str(p)
    return REPO + quote(rel)

def audit(df):
    """Steps 1 to 8 in one table: size, types, spaces, duplicates, memory, nulls."""
    text = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_datetime64_any_dtype(df[c])]
    spaces = {c: int((df[c].dropna().astype(str) != df[c].dropna().astype(str).str.strip()).sum()) for c in text}
    print(f"{len(df):,} rows x {df.shape[1]} columns | {df.duplicated().sum():,} exact duplicate rows | "
          f"{df.memory_usage(deep=True).sum() / 1e6:.1f} MB")
    return pd.DataFrame({"dtype": df.dtypes.astype(str), "unique": df.nunique(), "nulls": df.isna().sum(),
                         "null_%": (df.isna().mean() * 100).round(1), "stray_spaces": pd.Series(spaces),
                         "example": df.bfill().iloc[0].astype(str).str.slice(0, 32)}).reindex(df.columns)

M = {}        # every number quoted in the text comes from here
TESTS = []    # hypothesis tests, reported together with effect sizes

def record(question, method, p, effect, reading):
    TESTS.append({"H0 / question": question, "method": method, "p-value": f"{p:.2g}", "effect size": effect, "reading": reading})
