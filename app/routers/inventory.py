from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import require_role
from app.database import get_db
from app.models import Product, StockHistory, User
from app.schemas import StockChange

router = APIRouter()


@router.post("/products/{product_id}/add")
def add_stock(
    product_id: int,
    stock: StockChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    current_product = db.query(Product).filter(Product.id == product_id).first()
    if current_product is not None:
        prev_quantity = current_product.quantity
        current_product.quantity += stock.quantity
        history_entry = StockHistory(
            product_id=product_id,
            action="add_stock",
            quantity_changed=stock.quantity,
            prev_quantity=prev_quantity,
            new_quantity=current_product.quantity,
        )
        db.add(history_entry)
        db.commit()
        db.refresh(current_product)
        return {
            "product_id": product_id,
            "prev_quantity": prev_quantity,
            "updated_quantity": current_product.quantity,
        }
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.post("/products/{product_id}/sell")
def sell_stock(
    product_id: int,
    stock: StockChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    current_product = db.query(Product).filter(Product.id == product_id).first()
    if current_product is not None:
        prev_quantity = current_product.quantity
        if prev_quantity - stock.quantity >= 0:
            current_product.quantity -= stock.quantity
            history_entry = StockHistory(
                product_id=product_id,
                action="sell_stock",
                quantity_changed=stock.quantity,
                prev_quantity=prev_quantity,
                new_quantity=current_product.quantity,
            )
            db.add(history_entry)
            db.commit()
            db.refresh(current_product)
            return {
                "product_id": product_id,
                "prev_quantity": prev_quantity,
                "updated_quantity": current_product.quantity,
            }
        else:
            raise HTTPException(status_code=400, detail="Insufficient stock")
    else:
        raise HTTPException(status_code=404, detail="Product not found")


@router.get("/inventory/low-stock")
def get_low_stock_products(
    threshold: int = Query(default=10, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    low_products = db.query(Product).filter(Product.quantity <= threshold).all()
    return low_products


@router.get("/inventory/history")
def get_stock_history(
    limit: int = Query(default=4, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    history_entries = (
        db.query(StockHistory)
        .order_by(StockHistory.id.desc())
        .limit(limit)
        .all()
    )
    return history_entries


@router.get("/inventory/{product_id}/history")
def get_product_history(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    current_product = db.query(Product).filter(Product.id == product_id).first()
    if current_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        product_history = (
            db.query(StockHistory)
            .filter(StockHistory.product_id == product_id)
            .all()
        )
        return product_history


@router.get("/inventory/summary")
def get_inventory_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["employee", "admin"])),
):
    total_products = db.query(func.count(Product.id)).scalar()
    total_stock = db.query(func.sum(Product.quantity)).scalar() or 0
    total_units_added = (
        db.query(func.sum(StockHistory.quantity_changed))
        .filter(StockHistory.action == "add_stock")
        .scalar()
        or 0
    )
    total_units_sold = (
        db.query(func.sum(StockHistory.quantity_changed))
        .filter(StockHistory.action == "sell_stock")
        .scalar()
        or 0
    )
    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "total_units_added": total_units_added,
        "total_units_sold": total_units_sold,
    }
