import json

with open("knowledge_base/restaurant.json", "r", encoding="utf-8") as file:
    restaurant_data = json.load(file)

print("Knowledge Base Loaded Successfully!")
print("Restaurant Name:", restaurant_data["restaurant"]["name"])

print("Menu Data:")
print(restaurant_data["menu"])