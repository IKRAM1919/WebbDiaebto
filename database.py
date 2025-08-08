from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
import psycopg2

# Charger les variables d'environnement depuis .env
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

# Création de l'engine SQLAlchemy
engine = create_engine(DATABASE_URL)

# Création de la session locale
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base déclarative pour les modèles
Base = declarative_base()

# Dépendance pour FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_connection():
    return psycopg2.connect(
        dbname="medecin_db",
        user="postgres",
        password="2026",
        host="localhost",
        port="5432"
    )
