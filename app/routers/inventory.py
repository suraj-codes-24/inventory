from fastapi import APIRouter,HTTPException
from datetime import datetime
from app.schemas import (
    StockChange
)
from app.storage import (
    products,
    stock_history,
)

router =APIRouter()


@router.post("/products/{product_id}/add")
def add_stock(product_id: int, stock: StockChange):
    if product_id in products:
        prev_quantity = products[product_id]["quantity"]
        products[product_id]["quantity"] += stock.quantity
        stock_history.append(
            {
                "product_id": product_id,
                "action": "add_stock",
                "quantity_changed": stock.quantity,
                "prev_quantity": prev_quantity,
                "new_quantity": products[product_id]["quantity"],
                "timestamp": datetime.now(),
            }
        )
        return {
            "product_id": product_id,
            "prev_quantity": prev_quantity,
            "updated_quantity": products[product_id]["quantity"],
        }
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.post("/products/{product_id}/sell")
def sell_stock(product_id: int, stock: StockChange):
    if product_id in products:
        prev_quantity = products[product_id]["quantity"]
        if prev_quantity - stock.quantity >= 0:
            products[product_id]["quantity"] -= stock.quantity
            stock_history.append(
                {
                    "product_id": product_id,
                    "action": "sell_stock",
                    "quantity_changed": stock.quantity,
                    "prev_quantity": prev_quantity,
                    "new_quantity": products[product_id]["quantity"],
                    "timestamp": datetime.now(),
                }
            )
            return {
                "product_id": product_id,
                "prev_quantity": prev_quantity,
                "updated_quantity": products[product_id]["quantity"],
            }
        else:
            raise HTTPException(status_code=400, detail="Insufficient stock")
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.get("/inventory/low-stock")
def get_low_stock_products(threshold: int = 10):
    low_products = []
    for product_id in products:
        if products[product_id]["quantity"] <= threshold:
            low_products.append(products[product_id])
    return low_products


@router.get("/inventory/history")
def get_stock_history(limit: int = 4):
    if len(stock_history) >= limit:
        return stock_history[-limit:]
    else:
        return stock_history


@router.get("/inventory/{product_id}/history")
def get_product_history(product_id: int):
    product_history = []
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        for entry in stock_history:
            if entry["product_id"] == product_id:
                product_history.append(entry)
        return product_history


@router.get("/inventory/summary")
def get_inventory_summary():
    total_products = len(products)
    total_stock = 0
    total_units_added = 0
    total_units_sold = 0
    for product_id in products:
        total_stock += products[product_id]["quantity"]

    for index in range(len(stock_history)):
        if stock_history[index]["action"] == "add_stock":
            total_units_added += stock_history[index]["quantity_changed"]
        if stock_history[index]["action"] == "sell_stock":
            total_units_sold += stock_history[index]["quantity_changed"]
    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "total_units_added": total_units_added,
        "total_units_sold": total_units_sold,
    }
