from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Category(Base):
    __tablename__ = "categories"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    name       = Column(String(100), nullable=False, unique=True)
    url        = Column(Text)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    products = relationship(
        "MarketProduct", back_populates="category", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Category name={self.name!r}>"


class MarketProduct(Base):
    __tablename__ = "market_products"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    category_id     = Column(Integer, ForeignKey("categories.id"), nullable=False)
    title           = Column(String(500), nullable=False)
    price           = Column(Float)
    rating          = Column(Float)
    num_ratings     = Column(Integer, default=0)
    availability    = Column(String(50))
    seller          = Column(String(200))
    product_url     = Column(Text)
    scraped_at      = Column(DateTime, default=datetime.utcnow)

    category   = relationship("Category", back_populates="products")
    snapshots  = relationship(
        "StockSnapshot", back_populates="product", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<MarketProduct title={self.title[:40]!r} price={self.price}>"


class StockSnapshot(Base):
    __tablename__ = "stock_snapshots"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    product_id  = Column(Integer, ForeignKey("market_products.id"), nullable=False)
    price       = Column(Float)
    in_stock    = Column(Boolean)
    rating      = Column(Float)
    num_ratings = Column(Integer)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("MarketProduct", back_populates="snapshots")


class Keyword(Base):
    __tablename__ = "keywords"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    word        = Column(String(100), nullable=False)
    score       = Column(Float)
    frequency   = Column(Integer)
    extracted_at = Column(DateTime, default=datetime.utcnow)
