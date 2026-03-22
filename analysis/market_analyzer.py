import logging
import math
import re
from collections import Counter
from typing import Optional

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def calculate_opportunity_score(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if df.empty:
        return df

    df["rating_norm"] = (df["rating"] - 1) / 4

    df["avail_norm"] = (df["availability"] == "In stock").astype(float)

    if df["price"].nunique() > 1:
        min_p = df["price"].min()
        max_p = df["price"].max()
        df["price_norm"] = 1 - (df["price"] - min_p) / (max_p - min_p + 1e-9)
    else:
        df["price_norm"] = 0.5

    max_r = df["num_ratings"].max() if df["num_ratings"].max() > 0 else 1
    df["rating_cnt_norm"] = df["num_ratings"].apply(lambda x: math.sqrt(x) / math.sqrt(max_r))

    df["opportunity_score"] = (
        df["rating_norm"]     * 40 +
        df["avail_norm"]      * 25 +
        df["price_norm"]      * 20 +
        df["rating_cnt_norm"] * 15
    ).round(1)

    return df


def category_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    return df.groupby("category").agg(
        product_count    = ("title",             "count"),
        avg_price        = ("price",             "mean"),
        min_price        = ("price",             "min"),
        max_price        = ("price",             "max"),
        avg_rating       = ("rating",            "mean"),
        stock_pct        = ("availability",      lambda x: (x == "In stock").mean() * 100),
        avg_opportunity  = ("opportunity_score", "mean"),
    ).round(2).sort_values("avg_opportunity", ascending=False).reset_index()


def top_opportunities(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if df.empty or "opportunity_score" not in df.columns:
        return pd.DataFrame()
    cols = ["title", "category", "price", "rating", "availability", "opportunity_score"]
    return (
        df[cols]
        .sort_values("opportunity_score", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )


def extract_keywords(df: pd.DataFrame, category: Optional[str] = None,
                     top_n: int = 20) -> list[tuple]:
    if df.empty:
        return []

    if category:
        df = df[df["category"] == category]

    STOP_WORDS = {
        "the", "a", "an", "and", "or", "of", "in", "to", "for", "by",
        "with", "on", "at", "is", "it", "its", "this", "that", "be",
        "are", "was", "were", "as", "from", "book", "edition", "volume",
    }

    titles = df["title"].dropna().tolist()
    all_words = []
    for title in titles:
        words = re.findall(r"[a-zA-ZığüşöçİĞÜŞÖÇ]{3,}", title.lower())
        all_words.extend([w for w in words if w not in STOP_WORDS])

    freq = Counter(all_words)
    total = sum(freq.values())
    num_docs = len(titles)

    results = []
    for word, count in freq.most_common(top_n * 2):
        if count < 2:
            continue
        tf  = count / total
        idf = math.log((num_docs + 1) / (count + 1)) + 1
        score = round(tf * idf * 100, 3)
        results.append((word, score, count))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_n]


def price_distribution(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    return {
        "min":    round(df["price"].min(), 2),
        "max":    round(df["price"].max(), 2),
        "mean":   round(df["price"].mean(), 2),
        "median": round(df["price"].median(), 2),
        "std":    round(df["price"].std(), 2),
        "q25":    round(df["price"].quantile(0.25), 2),
        "q75":    round(df["price"].quantile(0.75), 2),
    }
