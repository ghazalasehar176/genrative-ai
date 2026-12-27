
from tools.complaint_tools import submit_complaint

result = submit_complaint(
    order_id="ORD-25D003F4",
    description="My food delivery was delayed."
)

print("COMPLAINT TEST RESULT:")
print(result)
