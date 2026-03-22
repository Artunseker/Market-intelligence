# Market Intelligence

Scrape category listings (default demo: [books.toscrape.com](https://books.toscrape.com)), score “opportunity” from price, rating, stock, and reviews, and export charts plus a self-contained HTML report.

**Stack:** Python, BeautifulSoup, pandas, scikit-learn (dependency), SQLAlchemy, matplotlib, Typer, Rich.

## Setup

```bash
cd pazar-istihbarati
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional
```

### Environment (optional)

`MARKET_BASE_URL` — base URL to scrape (default: `https://books.toscrape.com`).  
Categories are filtered with `TARGET_CATEGORIES` in `config.py`.

## Usage

```bash
python main.py --help

python main.py scrape --pages 3
python main.py analyze
python main.py report
python main.py top --n 10
```

## Opportunity score (weights)

Roughly: rating (40%), in-stock (25%), relative low price within the set (20%), review popularity (15%). See `analysis/market_analyzer.py`.

## Layout

- `scraper/` — fetch + parse listing pages  
- `database/` — categories, products, snapshots, keywords  
- `analysis/` — scoring, TF-IDF-style keywords, matplotlib charts  
- `reports/` — HTML report  

## Note

Demo data is English book listings. For real shops, change `MARKET_BASE_URL` and extend the scraper carefully, respecting legal and ethical constraints.
