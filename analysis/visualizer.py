import logging
from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import CHARTS_DIR, CHART_COLORS, CHART_BG, CHART_FG

logger = logging.getLogger(__name__)


def _theme(fig, *axes):
    fig.patch.set_facecolor(CHART_BG)
    for ax in axes:
        ax.set_facecolor(CHART_BG)
        ax.tick_params(colors=CHART_FG, labelsize=9)
        for lbl in [ax.xaxis.label, ax.yaxis.label, ax.title]:
            lbl.set_color(CHART_FG)
        for spine in ax.spines.values():
            spine.set_edgecolor("#2a2a4a")
        ax.grid(color="#2a2a4a", linestyle="--", linewidth=0.5, alpha=0.6)


def plot_category_avg_price(df: pd.DataFrame) -> Optional[Path]:
    if df.empty:
        return None
    grp = df.groupby("category")["price"].mean().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    _theme(fig, ax)
    bars = ax.barh(grp.index, grp.values,
                   color=[CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(grp))],
                   edgecolor="none", height=0.6)
    for bar, val in zip(bars, grp.values):
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height()/2,
                f"£{val:.2f}", va="center", ha="left", color=CHART_FG, fontsize=9)
    ax.set_xlabel("Average price (£)")
    ax.set_title("Average price by category", fontsize=14, pad=15)
    plt.tight_layout()
    out = CHARTS_DIR / "avg_price_by_category.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_category_avg_rating(df: pd.DataFrame) -> Optional[Path]:
    if df.empty:
        return None
    grp = df.groupby("category")["rating"].mean().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    _theme(fig, ax)
    colors = [CHART_COLORS[1] if v >= 3.5 else CHART_COLORS[4] for v in grp.values]
    bars = ax.barh(grp.index, grp.values, color=colors, height=0.6)
    ax.set_xlim(0, 5.5)
    for bar, val in zip(bars, grp.values):
        stars = "★" * round(val)
        ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2,
                f"{val:.1f} {stars}", va="center", ha="left", color=CHART_FG, fontsize=9)
    ax.set_xlabel("Average rating (1–5)")
    ax.set_title("Average rating by category", fontsize=14, pad=15)
    plt.tight_layout()
    out = CHARTS_DIR / "avg_rating_by_category.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_opportunity_top10(df: pd.DataFrame) -> Optional[Path]:
    if df.empty or "opportunity_score" not in df.columns:
        return None
    top = df.nlargest(10, "opportunity_score")[["title", "category", "opportunity_score"]].copy()
    top["short_title"] = top["title"].apply(lambda x: x[:35] + ("…" if len(x) > 35 else ""))

    fig, ax = plt.subplots(figsize=(11, 6))
    _theme(fig, ax)
    colors = [CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(top))]
    bars = ax.barh(top["short_title"], top["opportunity_score"],
                   color=colors, height=0.65)
    for bar, val in zip(bars, top["opportunity_score"]):
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height()/2,
                f"{val:.1f}", va="center", ha="left", color=CHART_FG, fontsize=9, fontweight="bold")
    ax.set_xlim(0, 105)
    ax.set_xlabel("Opportunity score (0–100)")
    ax.set_title("Top 10 by opportunity score", fontsize=14, pad=15)
    ax.invert_yaxis()
    plt.tight_layout()
    out = CHARTS_DIR / "top10_opportunities.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_price_distribution(df: pd.DataFrame) -> Optional[Path]:
    if df.empty:
        return None
    fig, ax = plt.subplots(figsize=(9, 5))
    _theme(fig, ax)
    ax.hist(df["price"], bins=25, color=CHART_COLORS[0], edgecolor=CHART_BG, alpha=0.85)
    ax.axvline(df["price"].mean(),   color=CHART_COLORS[1], linewidth=2, linestyle="--", label=f"Mean: £{df['price'].mean():.2f}")
    ax.axvline(df["price"].median(), color=CHART_COLORS[2], linewidth=2, linestyle=":",  label=f"Median: £{df['price'].median():.2f}")
    ax.set_xlabel("Price (£)")
    ax.set_ylabel("Product count")
    ax.set_title("Price distribution", fontsize=14, pad=15)
    legend = ax.legend(facecolor="#2a2a4a", edgecolor="#444466", labelcolor=CHART_FG)
    plt.tight_layout()
    out = CHARTS_DIR / "price_distribution.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_stock_pie(df: pd.DataFrame) -> Optional[Path]:
    if df.empty:
        return None
    counts = df["availability"].value_counts()
    fig, ax = plt.subplots(figsize=(6, 6))
    fig.patch.set_facecolor(CHART_BG)
    wedges, texts, autotexts = ax.pie(
        counts.values,
        labels=counts.index,
        colors=[CHART_COLORS[2], CHART_COLORS[1]],
        autopct="%1.1f%%",
        startangle=90,
        wedgeprops={"edgecolor": CHART_BG, "linewidth": 3},
    )
    for t in texts + autotexts:
        t.set_color(CHART_FG)
    ax.set_title("Stock availability", fontsize=14, pad=15, color=CHART_FG)
    plt.tight_layout()
    out = CHARTS_DIR / "stock_distribution.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_keyword_bar(keywords: list[tuple], category: str) -> Optional[Path]:
    if not keywords:
        return None
    words  = [kw[0] for kw in keywords[:15]]
    scores = [kw[1] for kw in keywords[:15]]
    fig, ax = plt.subplots(figsize=(10, 5))
    _theme(fig, ax)
    ax.bar(words, scores, color=CHART_COLORS[3], edgecolor="none")
    ax.set_ylabel("TF-IDF score")
    ax.set_title(f"Keywords — {category.title()}", fontsize=14, pad=15)
    plt.xticks(rotation=40, ha="right")
    plt.tight_layout()
    out = CHARTS_DIR / f"keywords_{category.replace(' ', '_')}.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out
