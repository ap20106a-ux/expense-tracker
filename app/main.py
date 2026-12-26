import datetime as dt
from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_db, get_user, router
from .budget import router as budget_router
from .categorizer import predict_category
from .models import Category, Expense, User

app = FastAPI(title="Expense Tracker")
app.include_router(router)
app.include_router(budget_router)


class ExpenseIn(BaseModel):
    category_id: int | None = None  # None means "choose automatically"
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    description: str = Field(min_length=1, max_length=255)
    date: dt.date = Field(default_factory=dt.date.today)


class ExpenseOut(ExpenseIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


def find_expense(expense_id: int, user: User, db: Session) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None or expense.user_id != user.id:
        raise HTTPException(404, "Expense not found")
    return expense


def set_category(data: ExpenseIn, db: Session) -> None:
    if data.category_id is None:
        name = predict_category(data.description)
        data.category_id = db.scalar(select(Category.id).where(Category.name == name))
    elif db.get(Category, data.category_id) is None:
        raise HTTPException(400, "Unknown category_id")


@app.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name} for c in db.scalars(select(Category))]


@app.post("/expenses", response_model=ExpenseOut, status_code=201)
def add_expense(data: ExpenseIn, user: User = Depends(get_user), db: Session = Depends(get_db)):
    set_category(data, db)
    expense = Expense(user_id=user.id, **data.model_dump())
    db.add(expense)
    db.commit()
    return expense


@app.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(user: User = Depends(get_user), db: Session = Depends(get_db)):
    query = select(Expense).where(Expense.user_id == user.id).order_by(Expense.date.desc())
    return db.scalars(query).all()


@app.put("/expenses/{expense_id}", response_model=ExpenseOut)
def edit_expense(expense_id: int, data: ExpenseIn, user: User = Depends(get_user), db: Session = Depends(get_db)):
    expense = find_expense(expense_id, user, db)
    set_category(data, db)
    for key, value in data.model_dump().items():
        setattr(expense, key, value)
    db.commit()
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, user: User = Depends(get_user), db: Session = Depends(get_db)):
    db.delete(find_expense(expense_id, user, db))
    db.commit()
