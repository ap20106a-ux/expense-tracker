from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import get_db, get_user
from .database import Base, engine
from .models import User


class Budget(Base):
    __tablename__ = "budgets"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))


# Creates the table if it doesn't exist yet
Budget.__table__.create(engine, checkfirst=True)


class BudgetIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


router = APIRouter()


@router.get("/budget")
def read_budget(user: User = Depends(get_user), db: Session = Depends(get_db)):
    budget = db.get(Budget, user.id)
    return {"amount": budget.amount if budget else None}


@router.put("/budget")
def save_budget(data: BudgetIn, user: User = Depends(get_user), db: Session = Depends(get_db)):
    db.merge(Budget(user_id=user.id, amount=data.amount))  # insert or update
    db.commit()
    return {"amount": data.amount}
