from fastapi import FastAPI, Query, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from pydantic import BaseModel
from database import get_session, engine, Base
from models import Store, Product, Order, OrderItem, Manager

Base.metadata.create_all(bind=engine)
app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# --- SCHÉMAS ---
class StoreCreate(BaseModel):
    name: str
    city: str | None = None

class ProductCreate(BaseModel):
    name: str
    brand: str | None = None
    price: float
    stock: int = 0
    store_id: int
    description: str | None = None
    category: str | None = None
    image_url: str | None = None

class OrderItemIn(BaseModel):
    product_id: int
    quantity: int

class OrderIn(BaseModel):
    customer_name: str
    customer_phone: str
    items: list[OrderItemIn]

# --- ROUTES MAGASINS ---
@app.get("/api/stores")
def list_stores(db: Session = Depends(get_session)):
    return db.execute(select(Store)).scalars().all()

@app.post("/api/stores")
def create_store(payload: StoreCreate, db: Session = Depends(get_session)):
    new_store = Store(**payload.model_dump())
    db.add(new_store)
    db.commit()
    db.refresh(new_store)
    return new_store

# --- ROUTES PRODUITS ---
@app.get("/api/products")
def list_products(q: str = None, store_id: int = None, db: Session = Depends(get_session)):
    stmt = select(Product)
    if store_id: stmt = stmt.where(Product.store_id == store_id)
    if q: stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    return db.execute(stmt).scalars().all()

@app.post("/api/products")
def create_product(payload: ProductCreate, db: Session = Depends(get_session)):
    new_product = Product(**payload.model_dump())
    db.add(new_product)
    db.commit()
    return new_product

@app.patch("/api/products/{id}/add-stock")
def add_stock(id: int, quantity: int, db: Session = Depends(get_session)):
    p = db.get(Product, id)
    if p:
        p.stock += quantity
        db.commit()
    return p

@app.delete("/api/products/{id}")
def delete_product(id: int, db: Session = Depends(get_session)):
    p = db.get(Product, id)
    if p:
        db.delete(p)
        db.commit()
    return {"status": "ok"}

# --- ROUTES COMMANDES ---
@app.post("/api/orders")
def create_order(payload: OrderIn, db: Session = Depends(get_session)):
    total = 0
    items_to_save = []
    for item in payload.items:
        p = db.get(Product, item.product_id)
        if not p or p.stock < item.quantity:
            raise HTTPException(400, "Stock insuffisant")
        total += p.price * item.quantity
        items_to_save.append((p, item.quantity))
    
    order = Order(customer_name=payload.customer_name, customer_phone=payload.customer_phone, total=total)
    db.add(order)
    db.flush()
    for p, qty in items_to_save:
        db.add(OrderItem(order_id=order.id, product_id=p.id, quantity=qty, unit_price=p.price))
        p.stock -= qty
    db.commit()
    return order

# --- creer des gerants ---


class LoginIn(BaseModel):
    username: str
    password: str

@app.post("/api/login")
def login(payload: LoginIn, db: Session = Depends(get_session)):
    manager = db.query(Manager).filter(
        Manager.username == payload.username, 
        Manager.password == payload.password
    ).first()
    if not manager:
        raise HTTPException(status_code=401, detail="Identifiants incorrects")
    
    # On récupère les infos du magasin pour l'affichage
    store = db.get(Store, manager.store_id)
    return {"store_id": manager.store_id, "store_name": store.name, "username": manager.username}


# --- partis de la creation des proprio de magasin ---

class ManagerCreate(BaseModel):
    username: str
    password: str
    store_id: int

@app.post("/api/managers")
def create_manager(payload: ManagerCreate, db: Session = Depends(get_session)):
    # On vérifie si le nom d'utilisateur existe déjà
    existing = db.query(Manager).filter(Manager.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ce nom d'utilisateur est déjà pris")
    
    new_manager = Manager(**payload.model_dump())
    db.add(new_manager)
    db.commit()
    return {"message": f"Compte créé pour {payload.username}"}

# Optionnel : une route pour voir la liste des gérants
@app.get("/api/managers")
def list_managers(db: Session = Depends(get_session)):
    return db.query(Manager).all()

# --- pour recevoir les commende des clients ---

@app.get("/api/admin/orders")
def get_manager_orders(store_id: int, db: Session = Depends(get_session)):
    # 1. Trouver tous les produits qui appartiennent à ce magasin
    product_ids = db.execute(
        select(Product.id).where(Product.store_id == store_id)
    ).scalars().all()

    # 2. Trouver toutes les lignes de commandes (OrderItem) liées à ces produits
    order_items = db.execute(
        select(OrderItem).where(OrderItem.product_id.in_(product_ids))
    ).scalars().all()

    # 3. Récupérer les IDs des commandes uniques
    order_ids = list(set([item.order_id for item in order_items]))

    # 4. Construire le résultat final
    result = []
    for oid in order_ids:
        order = db.get(Order, oid)
        if not order: continue

        # On récupère les items de CETTE commande pour CE magasin
        items_in_order = [it for it in order_items if it.order_id == oid]
        
        details = []
        for it in items_in_order:
            p = db.get(Product, it.product_id)
            details.append({
                "product_name": p.name,
                "quantity": it.quantity,
                "price": it.unit_price
            })

        result.append({
            "id": order.id,
            "customer_name": order.customer_name,
            "customer_phone": order.customer_phone,
            "total": order.total,
            "items": details
        })
    
    return result
