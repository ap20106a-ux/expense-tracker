from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Category

CATEGORIES = ["Food", "Travel", "Shopping", "Bills", "Entertainment", "Health", "Other"]

Base.metadata.create_all(engine)

with SessionLocal() as session:
    existing = set(session.scalars(select(Category.name)))
    session.add_all(Category(name=n) for n in CATEGORIES if n not in existing)
    session.commit()

print("Database ready.")

