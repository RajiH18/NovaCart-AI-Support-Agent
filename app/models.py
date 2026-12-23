from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text,
    DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(
        String(150),
        unique=True,
        nullable=False,
        index=True
    )


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    price_paise = Column(Integer, nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    warranty = Column(String(100))


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)

    order_number = Column(
        String(30),
        unique=True,
        nullable=False,
        index=True
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False
    )

    quantity = Column(Integer, default=1, nullable=False)
    status = Column(String(50), nullable=False)
    payment_status = Column(String(50), nullable=False)
    tracking_number = Column(String(100))
    estimated_delivery = Column(String(30))

    created_at = Column(DateTime, default=utc_now)

    updated_at = Column(
        DateTime,
        default=utc_now,
        onupdate=utc_now
    )

    customer = relationship("Customer")
    product = relationship("Product")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=True
    )

    message = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    priority = Column(String(20), default="medium")
    status = Column(String(30), default="open")
    created_at = Column(DateTime, default=utc_now)