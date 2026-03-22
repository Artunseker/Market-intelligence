import logging
from typing import Optional
from urllib.parse import urljoin

from scraper.base_scraper import BaseScraper

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import MARKET_BASE_URL, TARGET_CATEGORIES, PAGES_PER_CATEGORY

logger = logging.getLogger(__name__)

STAR_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class MarketScraper(BaseScraper):

    def get_categories(self) -> list[dict]:
        try:
            resp = self.fetch(MARKET_BASE_URL)
            soup = self.parse(resp.text)
            cats = []
            for li in soup.select("ul.nav-list li a"):
                name = li.get_text(strip=True).lower()
                if name in TARGET_CATEGORIES:
                    url = urljoin(MARKET_BASE_URL, li["href"])
                    cats.append({"name": name, "url": url})
            logger.info(f"{len(cats)} hedef kategori bulundu.")
            return cats
        except Exception as exc:
            logger.error(f"Kategori listesi alınamadı: {exc}")
            return []

    def scrape_category(self, category_name: str, category_url: str,
                        max_pages: int = PAGES_PER_CATEGORY) -> list[dict]:
        products = []
        url = category_url
        page = 0

        while url and page < max_pages:
            page += 1
            logger.info(f"  [{category_name}] Sayfa {page}: {url}")
            try:
                resp = self.fetch(url)
                soup = self.parse(resp.text)
                products.extend(self._parse_product_list(soup, category_name))

                next_btn = soup.select_one("li.next a")
                if next_btn:
                    url = urljoin(url, next_btn["href"])
                else:
                    break
            except Exception as exc:
                logger.error(f"Sayfa scrape hatası [{url}]: {exc}")
                break

        return products

    def _parse_product_list(self, soup, category_name: str) -> list[dict]:
        items = []
        for article in soup.select("article.product_pod"):
            try:
                h3 = article.find("h3")
                a  = h3.find("a") if h3 else None
                title_raw = a["title"] if a and a.has_attr("title") else (a.get_text(strip=True) if a else "?")
                product_url = urljoin(
                    f"{MARKET_BASE_URL}/catalogue/",
                    a["href"].replace("../", "") if a else ""
                )

                price_tag = article.find("p", class_="price_color")
                price = self.clean_price(price_tag.get_text(strip=True)) if price_tag else None

                rating_tag = article.find("p", class_="star-rating")
                rating_class = rating_tag["class"][1] if rating_tag else "One"
                rating = STAR_MAP.get(rating_class, 1)

                avail_tag = article.find("p", class_="availability")
                availability = "In stock" if avail_tag and "In stock" in avail_tag.get_text() else "Out of stock"

                if price is not None:
                    items.append({
                        "title":        title_raw,
                        "price":        price,
                        "rating":       rating,
                        "num_ratings":  0,
                        "availability": availability,
                        "seller":       "books.toscrape.com",
                        "url":          product_url,
                        "category":     category_name,
                    })
            except Exception as exc:
                logger.debug(f"Ürün parse hatası: {exc}")
                continue

        return items

    def scrape_product_detail(self, url: str) -> Optional[dict]:
        try:
            resp = self.fetch(url)
            soup = self.parse(resp.text)

            desc_tag = soup.select_one("#product_description ~ p")
            description = desc_tag.get_text(strip=True) if desc_tag else ""

            table = {}
            for row in soup.select("table.table tr"):
                th = row.find("th")
                td = row.find("td")
                if th and td:
                    table[th.get_text(strip=True)] = td.get_text(strip=True)

            return {
                "upc":         table.get("UPC", ""),
                "description": description[:500],
                "num_available": int(table.get("Availability", "0").replace("In stock (", "").replace(" available)", "")),
            }
        except Exception:
            return {}
