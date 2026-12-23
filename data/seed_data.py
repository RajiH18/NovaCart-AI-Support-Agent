from app.database import SessionLocal, init_db
from app.models import Customer, Product, Order


def seed_data():
    init_db()
    db = SessionLocal()

    try:
        if db.query(Customer).first():
            print("Database already contains customer data.")
            return

        customers = [
            Customer(
                name="Ananya Sharma",
                email="ananya@example.com"
            ),
            Customer(
                name="Rahul Kumar",
                email="rahul@example.com"
            )
        ]

        products = [
            Product(
                name="Wireless Headphones",
                description="Bluetooth 5.3, noise cancellation, 30-hour battery.",
                category="Electronics",
                price_paise=249900,
                stock=25,
                warranty="1 year"
            ),
            Product(
                name="Smart Watch",
                description="Heart rate monitor, fitness tracking and AMOLED display.",
                category="Electronics",
                price_paise=399900,
                stock=15,
                warranty="1 year"
            ),
            Product(
                name="Laptop Backpack",
                description="Water-resistant backpack for 15.6-inch laptops.",
                category="Accessories",
                price_paise=129900,
                stock=40,
                warranty="6 months"
            ),
            Product(
                name="Mechanical Keyboard",
                description="RGB backlight and mechanical switches.",
                category="Electronics",
                price_paise=299900,
                stock=0,
                warranty="1 year"
            ),
            Product(
                name="Wireless Mouse",
                description="Ergonomic design with adjustable DPI.",
                category="Accessories",
                price_paise=79900,
                stock=50,
                warranty="1 year"
            )
        ]

        db.add_all(customers + products)
        db.flush()

        orders = [
            Order(
                order_number="ORD1001",
                customer_id=customers[0].id,
                product_id=products[0].id,
                quantity=1,
                status="Shipped",
                payment_status="Paid",
                tracking_number="TRK100001",
                estimated_delivery="2026-12-26"
            ),
            Order(
                order_number="ORD1002",
                customer_id=customers[0].id,
                product_id=products[1].id,
                quantity=1,
                status="Processing",
                payment_status="Paid",
                estimated_delivery="2026-12-28"
            ),
            Order(
                order_number="ORD1003",
                customer_id=customers[1].id,
                product_id=products[2].id,
                quantity=1,
                status="Delivered",
                payment_status="Paid",
                tracking_number="TRK100003"
            ),
            Order(
                order_number="ORD1004",
                customer_id=customers[1].id,
                product_id=products[4].id,
                quantity=1,
                status="Payment Pending",
                payment_status="Pending"
            )
        ]

        db.add_all(orders)
        db.commit()

        print("Database seeded successfully!")
        print("Customers: 2")
        print("Products: 5")
        print("Orders: 4")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_data()