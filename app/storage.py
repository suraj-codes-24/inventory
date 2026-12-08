from datetime import datetime
products = {
    1: {"name": "Laptop", "price": 50000, "quantity": 5},
    2: {"name": "Mouse", "price": 500, "quantity": 20},
}
stock_history = []
for product_id in products:
    stock_history.append(
        {
            "product_id": product_id,
            "action": "created",
            "quantity_changed": products[product_id]["quantity"],
            "prev_quantity": 0,
            "new_quantity": products[product_id]["quantity"],
            "timestamp": datetime.now(),
        }
    )
next_id = 3

def next_index():
    global next_id
    prev_id=next_id
    next_id+=1
    return prev_id