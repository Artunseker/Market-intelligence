from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator

from config import DATABASE_URL
from database.models import Base, Category, MarketProduct, StockSnapshot, Keyword


engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    Base.metadata.create_all(engine)


@contextmanager
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_or_create_category(name: str, url: str) -> Category:
    with get_db() as db:
        cat = db.query(Category).filter(Category.name == name).first()
        if not cat:
            cat = Category(name=name, url=url)
            db.add(cat)
            db.flush()
        db.refresh(cat)
        db.expunge(cat)
        return cat


def get_all_categories():
    with get_db() as db:
        cats = db.query(Category).all()
        db.expunge_all()
        return cats


def upsert_product(category_id: int, title: str, price: float, rating: float,
                   num_ratings: int, availability: str, seller: str, url: str) -> MarketProduct:
    with get_db() as db:
        prod = db.query(MarketProduct).filter(
            MarketProduct.category_id == category_id,
            MarketProduct.title == title
        ).first()
        if prod:
            prod.price        = price
            prod.rating       = rating
            prod.num_ratings  = num_ratings
            prod.availability = availability
        else:
            prod = MarketProduct(
                category_id=category_id, title=title, price=price,
                rating=rating, num_ratings=num_ratings,
                availability=availability, seller=seller, product_url=url
            )
            db.add(prod)
        db.flush()
        snap = StockSnapshot(
            product_id=prod.id, price=price,
            in_stock=(availability == "In stock"),
            rating=rating, num_ratings=num_ratings,
        )
        db.add(snap)
        db.refresh(prod)
        db.expunge(prod)
        return prod


def get_products_by_category(category_id: int):
    with get_db() as db:
        prods = db.query(MarketProduct).filter(
            MarketProduct.category_id == category_id
        ).all()
        db.expunge_all()
        return prods


def get_all_products():
    with get_db() as db:
        prods = db.query(MarketProduct).all()
        db.expunge_all()
        return prods


def save_keywords(category_id: int, keyword_scores: list[tuple]):
    with get_db() as db:
        db.query(Keyword).filter(Keyword.category_id == category_id).delete()
        for word, score, freq in keyword_scores:
            kw = Keyword(
                category_id=category_id,
                word=word, score=score, frequency=freq
            )
            db.add(kw)


def get_keywords(category_id: int):
    with get_db() as db:
        kws = db.query(Keyword).filter(
            Keyword.category_id == category_id
        ).order_by(Keyword.score.desc()).all()
        db.expunge_all()
        return kws
