from app.features.auth.models import User
from app.infrastructure.database.session import SessionLocal
from app.features.ai.context import AIToolContext
from app.features.ai.adapters.movement import get_inventory_movements_tool


def test_movement_adapter():

    db = SessionLocal()

    try:
        # Load the actual ADMIN user.
        current_user = db.query(User).filter(User.id == 3).first()

        if current_user is None:
            raise ValueError("ADMIN test user not found.")

        context = AIToolContext(
            db=db,
            current_user=current_user,
        )

        test_cases = [
            {
                "name": "Samsung by product name",
                "product_name": "Samsung",
                "sku": None,
            },
            {
                "name": "Samsung by SKU",
                "product_name": None,
                "sku": "Admin-create1122",
            },
            {
                "name": "Ambiguous product name",
                "product_name": "Test Laptop",
                "sku": None,
            },
            {
                "name": "Product with no movement history",
                "product_name": "Dell Latitude 5559",
                "sku": None,
            },
            {
                "name": "Nonexistent product",
                "product_name": "Nonexistent Product 12345",
                "sku": None,
            },
        ]

        for case in test_cases:
            print(f"\n--- {case['name']} ---")

            result = get_inventory_movements_tool(
                context=context,
                product_name=case["product_name"],
                sku=case["sku"],
            )

            print(result.model_dump(mode="json"))

    finally:
        db.close()


if __name__ == "__main__":
    test_movement_adapter()
