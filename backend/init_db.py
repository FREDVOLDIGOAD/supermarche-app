# Fichier init_db.py
from database import SessionLocal, engine, Base
from models import Store, Product

# Créer les tables dans le fichier app.db
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Ajouter un magasin si la table est vide
if db.query(Store).count() == 0:
    magasin = Store(name="Mon Supermarché", city="Abidjan")
    db.add(magasin)
    db.flush() # Pour récupérer l'ID du magasin

    # Ajouter quelques produits
    p1 = Product(name="Pain", price=150, stock=20, store_id=magasin.id)
    p2 = Product(name="Lait", price=1000, stock=10, store_id=magasin.id)
    db.add_all([p1, p2])
    db.commit()
    print("Base de données initialisée !")
else:
    print("La base contient déjà des données.")

db.close()
