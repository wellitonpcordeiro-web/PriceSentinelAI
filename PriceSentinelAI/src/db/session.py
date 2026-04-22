import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://sentinel:sentinelpassword@localhost:5432/pricesentinel")

# Utilizando o pool_pre_ping para reconectar automaticamente em caso de queda do banco
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Cria as tabelas no banco de dados, se não existirem."""
    from src.db.models import Base
    Base.metadata.create_all(bind=engine)
