from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_role
from app.database import get_db
from app.models import Product, StockHistory, User
from app.schemas import ProductCreate, ProductUpdate

router = APIRouter()


@router.post("/products")
def create_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    new_product = Product(**product.model_dump())
    db.add(new_product)
    db.flush()
    history_entry = StockHistory(
        product_id=new_product.id,
        action="created",
        quantity_changed=product.quantity,
        prev_quantity=0,
        new_quantity=product.quantity,
    )
    db.add(history_entry)
    db.commit()
    db.refresh(new_product)
    return new_product


@router.get("/products/{product_id}")
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["customer", "employee", "admin"])),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        return product


@router.get("/products")
def get_all_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["customer", "employee", "admin"])),
):
    return db.query(Product).all()


@router.patch("/products/{product_id}")
def update_product(
    product_id: int,
    product: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    current_product = db.query(Product).filter(Product.id == product_id).first()
    if current_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        if product.price is not None:
            current_product.price = product.price
        if product.name is not None:
            current_product.name = product.name
    db.commit()
    db.refresh(current_product)
    return current_product


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    current_product = db.query(Product).filter(Product.id == product_id).first()
    if current_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    else:
        db.delete(current_product)
        db.commit()
        return {"message": "Product deleted successfully"}
