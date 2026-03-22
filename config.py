import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = f"sqlite:///{BASE_DIR / 'data' / 'market.db'}"

DATA_DIR    = BASE_DIR / "data"
OUTPUT_DIR  = BASE_DIR / "output"
CHARTS_DIR  = OUTPUT_DIR / "charts"

for d in [DATA_DIR, OUTPUT_DIR, CHARTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

MARKET_BASE_URL = os.getenv(
    "MARKET_BASE_URL", "https://books.toscrape.com"
).rstrip("/")

TARGET_CATEGORIES = [
    "mystery",
    "science-fiction",
    "romance",
    "fantasy",
    "thriller",
    "history",
    "horror",
    "travel",
    "food-and-drink",
    "business",
]

REQUEST_DELAY_MIN = 1.5
REQUEST_DELAY_MAX = 4.0
MAX_RETRIES       = 3
RETRY_WAIT        = 5
PAGES_PER_CATEGORY = 3

SCORE_WEIGHTS = {
    "rating":       0.40,
    "availability": 0.25,
    "price":        0.20,
    "reviews":      0.15,
}

CHART_COLORS = ["#6C63FF", "#FF6584", "#43C6AC", "#F7971E", "#FFD200",
                "#A8E6CF", "#FF8B94", "#81ECEC", "#FDCB6E", "#E17055"]
CHART_BG     = "#0F0F1A"
CHART_FG     = "#E8E8F0"
