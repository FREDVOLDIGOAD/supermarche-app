# ajouter_produits.py
from database import SessionLocal
from models import Product

db = SessionLocal()

# Liste des produits à ajouter
nouveaux_produits = [
    {"name": "Lait Peak", "brand": "Peak", "price": 900, "stock": 24, "store_id": 1},
    {"name": "Nescafé", "brand": "Nestlé", "price": 1200, "stock": 15, "store_id": 1},
    {"name": "Pâte à tartiner", "brand": "Choco", "price": 2500, "stock": 10, "store_id": 1},
    {"name": "Eau Minérale 1.5L", "brand": "Kirène", "price": 400, "stock": 100, "store_id": 1},
]

for item in nouveaux_produits:
    p = Product(**item)
    db.add(p)

db.commit()
db.close()
print("Tous les produits ont été ajoutés !")
