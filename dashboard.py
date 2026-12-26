import datetime as dt

import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"


def call(method, path, **kwargs):
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.request(method, API + path, headers=headers, timeout=10, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the API. Is uvicorn running?")
        st.stop()
    if response.status_code == 401 and token:  # login expired
        del st.session_state["token"]
        st.rerun()
    return response


def login_page():
    email = st.text_input("Email")
    password = st.text_input("Password (at least 8 characters)", type="password")
    left, right = st.columns(2)
    if left.button("Log in"):
        r = call("POST", "/login", data={"username": email, "password": password})
        if r.ok:
            st.session_state["token"] = r.json()["access_token"]
            st.rerun()
        st.error("Wrong email or password")
    if right.button("Sign up"):
        r = call("POST", "/signup", json={"email": email, "password": password})
        if r.ok:
            st.success("Account created. Now click Log in.")
        else:
            st.error("Could not sign up. Check the email and password, or log in if you have an account.")


def main_page():
    if st.sidebar.button("Log out"):
        del st.session_state["token"]
        st.rerun()

    saved = call("GET", "/budget").json()["amount"]
    budget = float(saved) if saved else 0.0
    new_budget = st.sidebar.number_input("Monthly budget (₹)", min_value=0.0, value=budget, step=500.0)
    if st.sidebar.button("Save budget") and new_budget > 0:
        call("PUT", "/budget", json={"amount": f"{new_budget:.2f}"})
        st.rerun()

    categories = {c["id"]: c["name"] for c in call("GET", "/categories").json()}

    with st.form("add", clear_on_submit=True):
        st.subheader("Add expense")
        amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0)
        category = st.selectbox("Category", [None, *categories],
                                format_func=lambda c: categories.get(c, "Auto-detect"))
        description = st.text_input("Description", max_chars=255)
        date = st.date_input("Date", dt.date.today())
        if st.form_submit_button("Add"):
            if amount > 0 and description.strip():
                r = call("POST", "/expenses", json={
                    "category_id": category, "amount": f"{amount:.2f}",
                    "description": description.strip(), "date": date.isoformat()})
                if r.ok:
                    st.success(f"Expense added to {categories[r.json()['category_id']]}")
                else:
                    st.error("Could not add the expense")
            else:
                st.warning("Enter an amount and a description")

    expenses = call("GET", "/expenses").json()
    if not expenses:
        st.info("No expenses yet. Add your first one.")
        return

    df = pd.DataFrame(expenses)
    df["amount"] = df["amount"].astype(float)
    df["category"] = df["category_id"].map(categories)
    df["month"] = df["date"].str[:7]

    month = st.selectbox("Month", sorted(df["month"].unique(), reverse=True))
    selected = df[df["month"] == month]

    total = selected["amount"].sum()
    st.metric("Total spent", f"₹{total:,.2f}")
    if budget:
        used = total / budget
        st.progress(min(used, 1.0), text=f"{used:.0%} of ₹{budget:,.2f} budget used")
        if used > 1:
            st.error(f"Over budget by ₹{total - budget:,.2f}")
        elif used >= 0.8:
            st.warning("You have used at least 80% of your budget")
    st.bar_chart(selected.groupby("category")["amount"].sum())
    st.dataframe(selected[["id", "date", "category", "description", "amount"]], hide_index=True)

    expense_id = st.selectbox("Expense ID to delete", selected["id"])
    if st.button("Delete"):
        call("DELETE", f"/expenses/{expense_id}")
        st.rerun()


st.title("Expense Tracker")
if "token" in st.session_state:
    main_page()
else:
    login_page()
