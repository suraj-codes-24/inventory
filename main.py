from fastapi import FastAPI
from app.routers import products, inventory
app = FastAPI()

@app.get("/")
def home():
    return {"message": "Inventory Management System API"}
    
app.include_router(products.router)
app.include_router(inventory.router)






