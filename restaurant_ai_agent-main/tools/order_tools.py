
import json
import os
import csv
import re
from datetime import datetime
from uuid import uuid4


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

MENU_FILE = os.path.join(
    BASE_DIR, "knowledge_base", "restaurant.json"
)

DATA_DIR = os.path.join(BASE_DIR, "data")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")


# -----------------------------------------
# LOAD RESTAURANT MENU
# -----------------------------------------

with open(MENU_FILE, "r", encoding="utf-8") as file:
    restaurant_data = json.load(file)

MENU = restaurant_data["menu"]


# -----------------------------------------
# DELIVERY AREAS
# -----------------------------------------

DELIVERY_AREAS = {
    "Clifton": {"fee": 100, "time": "30-40 minutes"},
    "DHA": {"fee": 150, "time": "35-50 minutes"},
    "Saddar": {"fee": 200, "time": "40-55 minutes"},
    "PECHS": {"fee": 250, "time": "45-60 minutes"}
}


# -----------------------------------------
# NORMALIZE DELIVERY AREA
# -----------------------------------------

def normalize_delivery_area(delivery_area):

    if not isinstance(delivery_area, str):
        return None

    area_input = delivery_area.strip().casefold()

    for area in DELIVERY_AREAS:
        if area.casefold() == area_input:
            return area

    return None


# -----------------------------------------
# VALIDATE COMPLETE DELIVERY ADDRESS
# -----------------------------------------

def validate_delivery_address(address):

    if not isinstance(address, str):
        return False, "Please provide your complete delivery address."

    address = re.sub(r"\s+", " ", address.strip())

    if len(address) < 8:
        return False, "Please provide your complete delivery address."

    normalized = address.casefold()

    # Reject only area names by themselves.
    area_only = {
        "dha",
        "clifton",
        "saddar",
        "pechs"
    }

    if normalized in area_only:
        return False, (
            "Please provide your house/flat number, building name, "
            "street or sector along with your delivery area."
        )

    # Reject area + phase/block/sector alone.
    area_only_pattern = (
        r"(dha|clifton|saddar|pechs)\s+"
        r"(phase|block|sector)\s+[a-z0-9-]+"
    )

    if re.fullmatch(area_only_pattern, normalized):
        return False, (
            "Please provide a little more address detail, "
            "such as your house/flat number, building name or street."
        )

    return True, "Delivery address accepted."


# -----------------------------------------
# CALCULATE ORDER
# -----------------------------------------

def calculate_order(items, delivery_area):

    if not isinstance(items, list) or not items:
        return {
            "success": False,
            "message": "Please select at least one item."
        }

    order_items = []
    subtotal = 0

    for item in items:

        if not isinstance(item, dict):
            return {
                "success": False,
                "message": "Invalid order item."
            }

        item_id = str(item.get("item_id", "")).strip().upper()
        quantity = item.get("quantity")

        if not isinstance(quantity, int) or isinstance(quantity, bool):
            return {
                "success": False,
                "message": "Quantity must be a whole number."
            }

        if quantity < 1 or quantity > 20:
            return {
                "success": False,
                "message": "Quantity must be between 1 and 20."
            }

        menu_item = next(
            (
                food for food in MENU
                if str(food["id"]).upper() == item_id
            ),
            None
        )

        if menu_item is None:
            return {
                "success": False,
                "message": f"Invalid menu item: {item_id}"
            }

        item_total = menu_item["price"] * quantity
        subtotal += item_total

        order_items.append({
            "item_id": item_id,
            "name": menu_item["name"],
            "quantity": quantity,
            "unit_price": menu_item["price"],
            "total": item_total
        })

    area = normalize_delivery_area(delivery_area)

    if area is None:
        return {
            "success": False,
            "message": (
                "Delivery is available only in "
                "Clifton, DHA, Saddar and PECHS."
            )
        }

    delivery = DELIVERY_AREAS[area]

    if subtotal < 800:
        return {
            "success": False,
            "message": (
                f"Minimum order is Rs. 800. "
                f"Your subtotal is Rs. {subtotal}."
            )
        }

    delivery_fee = delivery["fee"]
    grand_total = subtotal + delivery_fee

    return {
        "success": True,
        "items": order_items,
        "subtotal": subtotal,
        "delivery_area": area,
        "delivery_fee": delivery_fee,
        "delivery_time": delivery["time"],
        "grand_total": grand_total
    }


# -----------------------------------------
# SAVE CONFIRMED ORDER
# -----------------------------------------

def save_order(name, email, address, order_details):

    # Validate customer information
    if not all(
        isinstance(value, str) and value.strip()
        for value in [name, email, address]
    ):
        return {
            "success": False,
            "message": "Name, email and complete address are required."
        }

    # Validate email
    if not re.match(
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
        email.strip()
    ):
        return {
            "success": False,
            "message": "Please provide a valid email address."
        }

    # Validate complete delivery address
    address_valid, address_message = validate_delivery_address(address)

    if not address_valid:
        return {
            "success": False,
            "message": address_message
        }

    # Validate order details
    if not isinstance(order_details, dict):
        return {
            "success": False,
            "message": "Invalid order details. Please calculate again."
        }

    if not order_details.get("success"):
        return {
            "success": False,
            "message": "Order calculation must be completed first."
        }

    items = order_details.get("items")

    if not isinstance(items, list) or not items:
        return {
            "success": False,
            "message": "Order must contain at least one item."
        }

    delivery_area = normalize_delivery_area(
        order_details.get("delivery_area")
    )

    if delivery_area is None:
        return {
            "success": False,
            "message": "Invalid delivery area."
        }

    # Verify item details and recalculate subtotal
    verified_items = []
    verified_subtotal = 0

    for item in items:

        if not isinstance(item, dict):
            return {
                "success": False,
                "message": "Invalid item in order."
            }

        item_id = str(item.get("item_id", "")).strip().upper()
        quantity = item.get("quantity")

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity < 1
            or quantity > 20
        ):
            return {
                "success": False,
                "message": "Invalid item quantity."
            }

        menu_item = next(
            (
                food for food in MENU
                if str(food["id"]).upper() == item_id
            ),
            None
        )

        if menu_item is None:
            return {
                "success": False,
                "message": f"Invalid menu item: {item_id}"
            }

        item_total = menu_item["price"] * quantity
        verified_subtotal += item_total

        verified_items.append({
            "item_id": item_id,
            "name": menu_item["name"],
            "quantity": quantity,
            "unit_price": menu_item["price"],
            "total": item_total
        })

    if verified_subtotal < 800:
        return {
            "success": False,
            "message": "Minimum order amount is Rs. 800."
        }

    delivery = DELIVERY_AREAS[delivery_area]
    delivery_fee = delivery["fee"]
    grand_total = verified_subtotal + delivery_fee

    # Verify calculated amounts
    if (
        order_details.get("subtotal") != verified_subtotal
        or order_details.get("delivery_fee") != delivery_fee
        or order_details.get("grand_total") != grand_total
    ):
        return {
            "success": False,
            "message": (
                "Order total verification failed. "
                "Please calculate the order again."
            )
        }

    # Create data directory
    os.makedirs(DATA_DIR, exist_ok=True)

    file_exists = os.path.exists(ORDERS_FILE)

    order_id = "ORD-" + uuid4().hex[:8].upper()

    # Save order
    with open(
        ORDERS_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "order_id",
                "name",
                "email",
                "address",
                "items",
                "quantity",
                "total",
                "status",
                "created_at"
            ]
        )

        if not file_exists or os.path.getsize(ORDERS_FILE) == 0:
            writer.writeheader()

        writer.writerow({
            "order_id": order_id,
            "name": name.strip(),
            "email": email.strip(),
            "address": address.strip(),
            "items": json.dumps(verified_items),
            "quantity": sum(
                item["quantity"] for item in verified_items
            ),
            "total": grand_total,
            "status": "Confirmed",
            "created_at": datetime.now().isoformat()
        })

    return {
        "success": True,
        "order_id": order_id,
        "message": "Your order has been saved successfully."
    }


print("Order Management Tools Loaded Successfully!")
