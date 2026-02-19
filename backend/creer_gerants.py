from database import SessionLocal
from models import Manager, Store

db = SessionLocal()

def initialiser_systeme(username, password):
    # 1. On vérifie s'il y a au moins un magasin
    store = db.query(Store).first()
    
    if not store:
        print("Aucun magasin trouvé. Création d'un magasin par défaut...")
        store = Store(name="Mon Premier Magasin", city="Abidjan")
        db.add(store)
        db.flush() # On récupère l'ID sans fermer la transaction

    # 2. On vérifie si le gérant existe déjà
    existing_manager = db.query(Manager).filter(Manager.username == username).first()
    if existing_manager:
        print(f"Le gérant {username} existe déjà.")
        return

    # 3. On crée le gérant lié au magasin trouvé/créé
    nouveau_gerant = Manager(
        username=username,
        password=password,
        store_id=store.id
    )
    
    db.add(nouveau_gerant)
    db.commit()
    print(f"Succès !")
    print(f"Magasin utilisé : {store.name} (ID: {store.id})")
    print(f"Gérant créé : {username} (MDP: {password})")
    db.close()

if __name__ == "__main__":
    initialiser_systeme("moussa", "12345")
