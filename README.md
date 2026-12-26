# Expense Tracker

A full-stack expense tracker in Python with a FastAPI backend and a Streamlit dashboard.

![Dashboard](dashboard.png)

## Features
- Signup and login with bcrypt password hashing and JWT
- Add, view, edit and delete expenses through the API; each user sees only their own data
- Auto-categorisation using keyword rules, with a TF-IDF + logistic regression fallback
- Monthly totals, category chart and budget alerts

## Tech stack
FastAPI, SQLAlchemy, SQLite, Streamlit, pandas, scikit-learn

## Run locally
```
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python init_db.py
```

Start the API:
```
python -m uvicorn app.main:app --reload
```

In a second terminal (with `.venv` activated), start the dashboard:
```
python -m streamlit run dashboard.py
```

Dashboard: http://localhost:8501  
API docs: http://127.0.0.1:8000/docs

## Limitations
The categorisation model is trained on a small sample dataset, so it can guess wrong or answer "Other".
