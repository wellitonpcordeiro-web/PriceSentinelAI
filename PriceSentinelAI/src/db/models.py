import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, JSON, ForeignKey, DateTime, BigInteger
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import UUID

Base = declarative_base()

class Source(Base):
    __tablename__ = 'sources'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    base_url = Column(String(255), nullable=False)
    scraper_strategy = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    product_links = relationship("ProductLink", back_populates="source")

class Product(Base):
    __tablename__ = 'products'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    normalized_name = Column(String(255), nullable=False)
    brand = Column(String(100))
    category = Column(String(100))
    attributes = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    product_links = relationship("ProductLink", back_populates="product")

class ProductLink(Base):
    __tablename__ = 'product_links'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey('products.id'))
    source_id = Column(UUID(as_uuid=True), ForeignKey('sources.id'))
    url = Column(String, unique=True, nullable=False)
    raw_title = Column(String(500))
    is_active = Column(Boolean, default=True)
    last_scraped_at = Column(DateTime)

    product = relationship("Product", back_populates="product_links")
    source = relationship("Source", back_populates="product_links")
    price_history = relationship("PriceHistory", back_populates="product_link")

class PriceHistory(Base):
    __tablename__ = 'price_history'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    product_link_id = Column(UUID(as_uuid=True), ForeignKey('product_links.id'))
    price = Column(Float, nullable=False)
    discount_price = Column(Float)
    is_available = Column(Boolean, default=True)
    ai_confidence_score = Column(Float)
    sentiment_score = Column(Float)
    is_outdated_tech = Column(Boolean, default=False)
    ai_analysis_verdict = Column(String(1000))
    scraped_at = Column(DateTime, default=datetime.utcnow)

    product_link = relationship("ProductLink", back_populates="price_history")

class Alert(Base):
    __tablename__ = 'alerts'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(100), default="generic_user")
    product_id = Column(UUID(as_uuid=True), ForeignKey('products.id'))
    target_price = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
