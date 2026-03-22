import base64
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import OUTPUT_DIR, CHARTS_DIR
from database.db import get_all_categories, get_products_by_category, get_keywords
from analysis.market_analyzer import (
    calculate_opportunity_score, category_summary, top_opportunities, price_distribution
)
from analysis.visualizer import (
    plot_category_avg_price, plot_category_avg_rating, plot_opportunity_top10,
    plot_price_distribution, plot_stock_pie, plot_keyword_bar
)

logger = logging.getLogger(__name__)


def _b64_img(path: Path) -> str:
    if not path or not path.exists():
        return ""
    with open(path, "rb") as f:
        return f'<img class="chart-img" src="data:image/png;base64,{base64.b64encode(f.read()).decode()}" alt="chart">'


HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Market Intelligence Report</title>
<style>
:root{{
  --bg:#0f0f1a;--card:#1a1a2e;--card2:#16213e;--text:#e8e8f0;--muted:#8888aa;
  --accent:#6c63ff;--green:#43c6ac;--red:#ff6584;--gold:#ffd200;--orange:#f7971e;--border:#2a2a4a;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh}}
header{{position:relative;background:linear-gradient(135deg,#6c63ff,#43c6ac);padding:2.5rem 2rem;color:#fff;overflow:hidden}}
header::before{{content:'📊';font-size:8rem;position:absolute;top:-1rem;right:2rem;opacity:.08}}
header h1{{font-size:2.5rem;font-weight:900;letter-spacing:-1.5px;margin-bottom:.5rem}}
header .subtitle{{opacity:.85;font-size:1rem}}
.container{{max-width:1280px;margin:0 auto;padding:2.5rem 2rem}}
/* Stats grid */
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:1rem;margin-bottom:2.5rem}}
.stat{{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:1.4rem;text-align:center;transition:transform .2s}}
.stat:hover{{transform:translateY(-3px)}}
.stat .val{{font-size:2.2rem;font-weight:900}}
.stat .lbl{{font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:1.2px;margin-top:.3rem}}
/* Section */
.section{{margin:2.5rem 0}}
.section-title{{font-size:1.25rem;font-weight:800;margin-bottom:1.2rem;display:flex;align-items:center;gap:.5rem;color:var(--accent);border-bottom:1px solid var(--border);padding-bottom:.6rem}}
/* Chart grid */
.chart-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:1.5rem}}
.chart-card{{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:1.2rem}}
.chart-img{{width:100%;border-radius:12px}}
/* Tables */
table{{width:100%;border-collapse:collapse;background:var(--card);border-radius:16px;overflow:hidden;font-size:.88rem}}
thead th{{background:var(--card2);padding:.8rem 1rem;text-align:left;font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px;font-weight:700}}
tbody td{{padding:.7rem 1rem;border-top:1px solid var(--border)}}
tbody tr:hover td{{background:rgba(108,99,255,.06)}}
/* Badges */
.badge{{display:inline-block;padding:.25rem .7rem;border-radius:99px;font-size:.72rem;font-weight:700;text-transform:uppercase}}
.b-gold{{background:rgba(255,210,0,.15);color:var(--gold);border:1px solid var(--gold)}}
.b-green{{background:rgba(67,198,172,.15);color:var(--green);border:1px solid var(--green)}}
.b-red{{background:rgba(255,101,132,.15);color:var(--red);border:1px solid var(--red)}}
.b-orange{{background:rgba(247,151,30,.15);color:var(--orange);border:1px solid var(--orange)}}
/* Score bar */
.score-bar{{background:#2a2a4a;height:6px;border-radius:99px;overflow:hidden;margin-top:.35rem}}
.score-fill{{height:100%;border-radius:99px;background:linear-gradient(90deg,#6c63ff,#43c6ac)}}
/* Keyword chips */
.chips{{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.8rem}}
.chip{{background:rgba(108,99,255,.15);color:var(--accent);border:1px solid rgba(108,99,255,.4);border-radius:99px;padding:.25rem .75rem;font-size:.8rem;font-weight:600}}
footer{{text-align:center;padding:2rem;color:var(--muted);font-size:.82rem;border-top:1px solid var(--border);margin-top:3rem}}
</style>
</head>
<body>
<header>
  <h1>Market Intelligence</h1>
  <div class="subtitle">E-commerce scrape report &nbsp;•&nbsp; {generated_at}</div>
</header>
<div class="container">

  <!-- KPI Stats -->
  <div class="stats">
    <div class="stat"><div class="val" style="color:var(--accent)">{total_products}</div><div class="lbl">Products</div></div>
    <div class="stat"><div class="val" style="color:var(--gold)">{total_categories}</div><div class="lbl">Categories</div></div>
    <div class="stat"><div class="val" style="color:var(--green)">{in_stock_pct}%</div><div class="lbl">In stock</div></div>
    <div class="stat"><div class="val" style="color:var(--orange)">£{avg_price}</div><div class="lbl">Avg price</div></div>
    <div class="stat"><div class="val" style="color:var(--red)">{avg_rating}★</div><div class="lbl">Avg rating</div></div>
    <div class="stat"><div class="val" style="color:var(--green)">{top_score}</div><div class="lbl">Top opportunity score</div></div>
  </div>

  <!-- Charts Row 1 -->
  <div class="section">
    <div class="section-title">📈 Overview</div>
    <div class="chart-grid">
      <div class="chart-card">{chart_avg_price}</div>
      <div class="chart-card">{chart_avg_rating}</div>
    </div>
  </div>

  <!-- Charts Row 2 -->
  <div class="section">
    <div class="section-title">🎯 Opportunities</div>
    <div class="chart-grid">
      <div class="chart-card">{chart_top10}</div>
      <div class="chart-card">{chart_price_dist}</div>
    </div>
  </div>

  <!-- Stock Pie + Keywords -->
  <div class="section">
    <div class="section-title">📦 Stock & keywords</div>
    <div class="chart-grid">
      <div class="chart-card" style="display:flex;align-items:center;justify-content:center">{chart_stock}</div>
      <div class="chart-card">{chart_keywords}</div>
    </div>
  </div>

  <!-- Top Opportunities Table -->
  <div class="section">
    <div class="section-title">🏆 Top opportunities</div>
    <table>
      <thead><tr><th>#</th><th>Product</th><th>Category</th><th>Price</th><th>Rating</th><th>Stock</th><th>Score</th></tr></thead>
      <tbody>{top_rows}</tbody>
    </table>
  </div>

  <!-- Category Summary Table -->
  <div class="section">
    <div class="section-title">📊 By category</div>
    <table>
      <thead><tr><th>Category</th><th>Products</th><th>Avg £</th><th>Min–Max</th><th>Avg ★</th><th>Stock %</th><th>Avg score</th></tr></thead>
      <tbody>{cat_rows}</tbody>
    </table>
  </div>

</div>
<footer>Market Intelligence — demo data: books.toscrape.com</footer>
</body>
</html>"""


def generate_report() -> Path:
    categories = get_all_categories()
    all_rows   = []

    for cat in categories:
        prods = get_products_by_category(cat.id)
        for p in prods:
            all_rows.append({
                "category":     cat.name,
                "title":        p.title,
                "price":        p.price or 0,
                "rating":       p.rating or 0,
                "num_ratings":  p.num_ratings or 0,
                "availability": p.availability or "Unknown",
            })

    df = pd.DataFrame(all_rows)
    if not df.empty:
        df = calculate_opportunity_score(df)

    total_products   = len(df)
    total_categories = df["category"].nunique() if not df.empty else 0
    in_stock_pct     = round((df["availability"] == "In stock").mean() * 100, 1) if not df.empty else 0
    avg_price        = round(df["price"].mean(), 2) if not df.empty else 0
    avg_rating_val   = round(df["rating"].mean(), 2) if not df.empty else 0
    top_score        = round(df["opportunity_score"].max(), 1) if not df.empty and "opportunity_score" in df.columns else 0

    cp  = plot_category_avg_price(df)
    cr  = plot_category_avg_rating(df)
    ct  = plot_opportunity_top10(df)
    cpd = plot_price_distribution(df)
    cs  = plot_stock_pie(df)

    kw_chart = None
    if categories:
        kws = get_keywords(categories[0].id)
        kw_data = [(k.word, k.score, k.frequency) for k in kws[:15]]
        kw_chart = plot_keyword_bar(kw_data, categories[0].name)

    top = top_opportunities(df, 10) if not df.empty else pd.DataFrame()
    top_rows_html = ""
    for i, row in top.iterrows():
        score = row["opportunity_score"]
        score_color = "var(--gold)" if score >= 70 else ("var(--green)" if score >= 50 else "var(--muted)")
        stk = '<span class="badge b-green">✅ In stock</span>' if row["availability"] == "In stock" else '<span class="badge b-red">❌ Out</span>'
        top_rows_html += (
            f"<tr><td><b>{i+1}</b></td><td>{row['title'][:50]}</td>"
            f"<td><span class='badge b-orange'>{row['category'].title()}</span></td>"
            f"<td>£{row['price']:.2f}</td><td>{'★'*int(round(row['rating']))}</td>"
            f"<td>{stk}</td>"
            f"<td><b style='color:{score_color}'>{score}</b>"
            f"<div class='score-bar'><div class='score-fill' style='width:{score}%'></div></div></td></tr>"
        )

    cat_sum = category_summary(df) if not df.empty else pd.DataFrame()
    cat_rows_html = ""
    for _, row in cat_sum.iterrows():
        cat_rows_html += (
            f"<tr><td><b>{row['category'].title()}</b></td>"
            f"<td>{int(row['product_count'])}</td>"
            f"<td>£{row['avg_price']:.2f}</td>"
            f"<td>£{row['min_price']:.2f} – £{row['max_price']:.2f}</td>"
            f"<td>{'★'*int(round(row['avg_rating']))}</td>"
            f"<td>{row['stock_pct']:.1f}%</td>"
            f"<td><b>{row['avg_opportunity']:.1f}</b></td></tr>"
        )

    html = HTML.format(
        generated_at     = datetime.now().strftime("%d.%m.%Y %H:%M"),
        total_products   = total_products,
        total_categories = total_categories,
        in_stock_pct     = in_stock_pct,
        avg_price        = avg_price,
        avg_rating       = avg_rating_val,
        top_score        = top_score,
        chart_avg_price  = _b64_img(cp),
        chart_avg_rating = _b64_img(cr),
        chart_top10      = _b64_img(ct),
        chart_price_dist = _b64_img(cpd),
        chart_stock      = _b64_img(cs),
        chart_keywords   = _b64_img(kw_chart),
        top_rows         = top_rows_html or "<tr><td colspan='7' style='text-align:center;color:var(--muted)'>Veri yok</td></tr>",
        cat_rows         = cat_rows_html or "<tr><td colspan='7' style='text-align:center;color:var(--muted)'>Veri yok</td></tr>",
    )

    out = OUTPUT_DIR / "market_report.html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    logger.info(f"Market raporu oluşturuldu: {out}")
    return out
