
import os
import csv
from datetime import datetime
from uuid import uuid4

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")
COMPLAINTS_FILE = os.path.join(DATA_DIR, "complaints.csv")


def verify_order(order_id):
    """Check whether an Order ID exists."""

    if not os.path.exists(ORDERS_FILE):
        return False

    with open(ORDERS_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if row["order_id"] == order_id.strip().upper():
                return True

    return False


def submit_complaint(order_id, description):
    """Verify Order ID and save customer complaint."""

    order_id = order_id.strip().upper()
    description = description.strip()

    if not order_id or not description:
        return {
            "success": False,
            "message": "Order ID and complaint description are required."
        }

    # Verify order
    if not verify_order(order_id):
        return {
            "success": False,
            "message": "Invalid Order ID. Please provide a valid order ID."
        }

    os.makedirs(DATA_DIR, exist_ok=True)

    file_exists = os.path.exists(COMPLAINTS_FILE)

    complaint_id = "CMP-" + uuid4().hex[:8].upper()

    with open(COMPLAINTS_FILE, "a", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "complaint_id",
                "order_id",
                "description",
                "status",
                "created_at"
            ]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "complaint_id": complaint_id,
            "order_id": order_id,
            "description": description,
            "status": "Pending Review",
            "created_at": datetime.now().isoformat()
        })

    return {
        "success": True,
        "complaint_id": complaint_id,
        "message": "Your complaint has been recorded. The manager will review it within 2 working days."
    }
