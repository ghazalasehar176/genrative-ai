
from tools.reservation_tools import create_reservation

# Same date and time par second booking
result = create_reservation(
    name="Second Customer",
    email="second@example.com",
    reservation_date="2026-12-26",
    start_time="18:00",
    party_size=3
)

print("DOUBLE BOOKING TEST:")
print(result)
