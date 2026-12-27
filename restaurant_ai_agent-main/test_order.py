
from tools.order_tools import calculate_order, save_order

result = calculate_order(
    items=[
        {"item_id": "M3", "quantity": 2},
        {"item_id": "B2", "quantity": 1}
    ],
    delivery_area="Clifton"
)

if result["success"]:
    print("ORDER SUMMARY:")
    print(result)

    confirmation = input("\nConfirm order? (yes/no): ")

    if confirmation.lower() == "yes":
        saved = save_order(
            name="Test Customer",
            email="test@example.com",
            address="Clifton, Karachi",
            order_details=result
        )

        print("\nORDER SAVED:")
        print(saved)
    else:
        print("Order cancelled.")
else:
    print(result["message"])
