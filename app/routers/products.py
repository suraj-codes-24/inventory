from fastapi import APIRouter,HTTPException
from datetime import datetime
from app.schemas import (
    ProductUpdate,
    ProductCreate
)
from app.storage import (
    products,
    stock_history,
    next_index
)

router =APIRouter()




@router.post("/products")
def create_product(product: ProductCreate):
    product_id = next_index()
    product_data = product.model_dump()
    products[product_id] = product_data
    stock_history.append(
        {
            "product_id": product_id,
            "action": "created",
            "quantity_changed": product.quantity,
            "prev_quantity": 0,
            "new_quantity": product.quantity,
            "timestamp": datetime.now(),
        }
    )
    return {"id": product_id, "product_data": product_data}


@router.get("/products/{product_id}")
def get_product(product_id: int):
    if product_id in products:
        return {"id": product_id, "product_data": products[product_id]}
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.get("/products")
def get_all_products():
    return products


@router.patch("/products/{product_id}")
def update_product(product_id: int, product: ProductUpdate):
    if product_id in products:
        if product.name is not None:
            products[product_id]["name"] = product.name
        if product.price is not None:
            products[product_id]["price"] = product.price
        return {"id": product_id, "product_data": products[product_id]}
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.delete("/products/{product_id}")
def delete_product(product_id: int):
    if product_id in products:
        del products[product_id]
        return {"message": "Product deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Product not found")
