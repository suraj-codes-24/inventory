from fastapi import FastAPI

from app import models
from app.database import Base, engine
from app.routers import auth, inventory, products

Base.metadata.create_all(bind=engine)
app = FastAPI()


@app.get("/")
def home():
    return {"message": "Inventory Management System API"}


app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(auth.router)
