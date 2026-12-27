
import os
import csv
import re
from datetime import datetime, date, time, timedelta, timezone
from uuid import uuid4

try:
    from zoneinfo import ZoneInfo
    KARACHI_TZ = ZoneInfo("Asia/Karachi")
except Exception:
    # Karachi uses UTC+5
    KARACHI_TZ = timezone(timedelta(hours=5))


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
RESERVATIONS_FILE = os.path.join(DATA_DIR, "reservations.csv")


# Restaurant tables
TABLES = {
    1: {"seats": 2, "area": "Indoor"},
    2: {"seats": 2, "area": "Indoor"},
    3: {"seats": 2, "area": "Indoor"},
    4: {"seats": 4, "area": "Indoor"},
    5: {"seats": 4, "area": "Indoor"},
    6: {"seats": 4, "area": "Indoor"},
    7: {"seats": 4, "area": "Indoor"},
    8: {"seats": 6, "area": "Family Hall"},
    9: {"seats": 6, "area": "Family Hall"},
    10: {"seats": 10, "area": "Private Room"}
}


def get_karachi_now():
    """Return current date and time in Karachi."""
    return datetime.now(KARACHI_TZ)


def is_valid_reservation_time(
    reservation_date,
    start_time,
    weekday=None
):
    """Validate date, weekday, booking window and restaurant hours."""

    # Validate date format
    if not isinstance(reservation_date, str):
        return False, "Please provide a valid reservation date."

    try:
        booking_date = datetime.strptime(
            reservation_date.strip(), "%Y-%m-%d"
        ).date()
    except ValueError:
        return False, "Invalid date. Please use YYYY-MM-DD format."

    # Validate time format
    if not isinstance(start_time, str):
        return False, "Please provide a valid reservation time."

    try:
        booking_time = datetime.strptime(
            start_time.strip(), "%H:%M"
        ).time()
    except ValueError:
        return False, "Invalid time. Please use HH:MM format."

    now = get_karachi_now()
    today = now.date()

    # Reject past dates
    if booking_date < today:
        return False, "Past dates are not allowed. Please select a future date."

    # Reject bookings beyond 30 days
    if booking_date > today + timedelta(days=30):
        return False, "Reservations can only be made up to 30 days in advance."

    # Verify weekday if provided by the customer or AI
    actual_weekday = booking_date.strftime("%A")

    if weekday is not None:
        if not isinstance(weekday, str) or not weekday.strip():
            return False, "Please provide a valid weekday."

        if weekday.strip().casefold() != actual_weekday.casefold():
            return False, (
                f"The selected date is actually {actual_weekday}, "
                f"not {weekday.strip()}. Please confirm the correct date."
            )

    # Friday opening time is different
    if booking_date.weekday() == 4:
        opening_time = time(14, 0)
    else:
        opening_time = time(12, 0)

    # Last reservation starts at 9:30 PM
    last_start_time = time(21, 30)

    if booking_time < opening_time:
        return False, (
            f"Reservations on {actual_weekday} can start from "
            f"{opening_time.strftime('%I:%M %p')}."
        )

    if booking_time > last_start_time:
        return False, (
            "The latest available reservation start time is 9:30 PM."
        )

    # Reject past times on today's date
    booking_datetime = datetime.combine(
        booking_date, booking_time
    ).replace(tzinfo=KARACHI_TZ)

    if booking_date == today and booking_datetime <= now:
        return False, (
            "This time has already passed. "
            "Please select a future time."
        )

    return True, (
        f"Valid reservation time: {actual_weekday}, "
        f"{booking_date.strftime('%d %B %Y')} at "
        f"{booking_time.strftime('%I:%M %p')}."
    )


def find_available_table(reservation_date, start_time, party_size):
    """Find the smallest available table for 90 minutes."""

    if (
        not isinstance(party_size, int)
        or isinstance(party_size, bool)
        or party_size < 1
        or party_size > 10
    ):
        return None

    booking_start = datetime.strptime(
        f"{reservation_date} {start_time}",
        "%Y-%m-%d %H:%M"
    )

    booking_end = booking_start + timedelta(minutes=90)
    booked_tables = set()

    if os.path.exists(RESERVATIONS_FILE):
        with open(
            RESERVATIONS_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:
                if row.get("date") != reservation_date:
                    continue

                if row.get("status") != "Confirmed":
                    continue

                try:
                    existing_start = datetime.strptime(
                        f"{row['date']} {row['start_time']}",
                        "%Y-%m-%d %H:%M"
                    )

                    existing_end = (
                        existing_start + timedelta(minutes=90)
                    )

                    if (
                        booking_start < existing_end
                        and booking_end > existing_start
                    ):
                        booked_tables.add(int(row["table_no"]))

                except (ValueError, KeyError, TypeError):
                    continue

    suitable_tables = sorted(
        TABLES.items(),
        key=lambda item: item[1]["seats"]
    )

    for table_no, details in suitable_tables:
        if (
            details["seats"] >= party_size
            and table_no not in booked_tables
        ):
            return table_no

    return None


def create_reservation(
    name,
    email,
    reservation_date,
    start_time,
    party_size,
    weekday=None
):
    """Validate customer information and create reservation."""

    # Validate name
    if not isinstance(name, str) or not name.strip():
        return {
            "success": False,
            "message": "Please provide your full name."
        }

    name = name.strip()

    invalid_values = [
        "pending",
        "please provide",
        "not provided",
        "unknown",
        "n/a",
        "none"
    ]

    if any(value in name.casefold() for value in invalid_values):
        return {
            "success": False,
            "message": "A valid customer name is required. Please ask the customer."
        }

    # Validate email
    if not isinstance(email, str) or not email.strip():
        return {
            "success": False,
            "message": "Please provide your email address."
        }

    email = email.strip()

    if any(value in email.casefold() for value in invalid_values):
        return {
            "success": False,
            "message": "A valid email address is required."
        }

    email_pattern = (
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    )

    if not re.match(email_pattern, email):
        return {
            "success": False,
            "message": "Please provide a valid email address."
        }

    # Validate party size
    if not isinstance(party_size, int) or isinstance(party_size, bool):
        return {
            "success": False,
            "message": "Party size must be a whole number."
        }

    if party_size < 1:
        return {
            "success": False,
            "message": "Party size must be at least 1."
        }

    if party_size > 10:
        return {
            "success": False,
            "message": "For groups larger than 10, please contact the manager."
        }

    # Validate date, weekday and time
    valid, message = is_valid_reservation_time(
        reservation_date,
        start_time,
        weekday
    )

    if not valid:
        return {
            "success": False,
            "message": message
        }

    # Find available table
    table_no = find_available_table(
        reservation_date,
        start_time,
        party_size
    )

    if table_no is None:
        return {
            "success": False,
            "message": (
                "No suitable table is available at this time. "
                "Please try another time."
            )
        }

    # Save reservation
    os.makedirs(DATA_DIR, exist_ok=True)

    file_exists = (
        os.path.exists(RESERVATIONS_FILE)
        and os.path.getsize(RESERVATIONS_FILE) > 0
    )

    reservation_id = "RES-" + uuid4().hex[:8].upper()

    fieldnames = [
        "reservation_id",
        "name",
        "email",
        "date",
        "start_time",
        "party_size",
        "table_no",
        "status"
    ]

    with open(
        RESERVATIONS_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "reservation_id": reservation_id,
            "name": name,
            "email": email,
            "date": reservation_date,
            "start_time": start_time,
            "party_size": party_size,
            "table_no": table_no,
            "status": "Confirmed"
        })

    booking_date = datetime.strptime(
        reservation_date, "%Y-%m-%d"
    ).date()

    return {
        "success": True,
        "reservation_id": reservation_id,
        "name": name,
        "email": email,
        "date": reservation_date,
        "weekday": booking_date.strftime("%A"),
        "start_time": start_time,
        "party_size": party_size,
        "table_no": table_no,
        "message": "Reservation confirmed successfully."
    }
