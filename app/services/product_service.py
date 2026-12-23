from sqlalchemy.orm import Session
from app.models import Product


def search_products(db: Session, query: str) -> list:
    query = query.strip()

    if not query:
        return []

    products = (
        db.query(Product)
        .filter(
            Product.name.icontains(
                query,
                autoescape=True
            )
        )
        .limit(10)
        .all()
    )

    return [
        {
            "product_id": product.id,
            "name": product.name,
            "description": product.description,
            "category": product.category,
            "price": product.price_paise / 100,
            "currency": "INR",
            "stock": product.stock,
            "availability": (
                "In Stock"
                if product.stock > 0
                else "Out of Stock"
            ),
            "warranty": product.warranty
        }
        for product in products
    ]