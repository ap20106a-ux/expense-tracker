import os
import tempfile
import uuid

# Use a throwaway database. This must run before the app is imported.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db".replace("\\", "/")

from fastapi.testclient import TestClient

from app.main import app
import init_db  # noqa: F401  (creates the tables and categories)

client = TestClient(app)


def new_user():
    """Sign up a fresh user and return their login header."""
    email = f"{uuid.uuid4().hex}@example.com"
    password = "testpass123"
    assert client.post("/signup", json={"email": email, "password": password}).status_code == 201
    response = client.post("/login", data={"username": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def add_expense(headers, description="Swiggy order"):
    response = client.post("/expenses", headers=headers, json={"amount": "250", "description": description})
    assert response.status_code == 201
    return response.json()


def test_expenses_require_login():
    assert client.get("/expenses").status_code == 401


def test_wrong_password_is_rejected():
    response = client.post("/login", data={"username": "nobody@example.com", "password": "wrongpass1"})
    assert response.status_code == 401


def test_category_is_detected_automatically():
    headers = new_user()
    names = {c["id"]: c["name"] for c in client.get("/categories").json()}
    expense = add_expense(headers)
    assert names[expense["category_id"]] == "Food"


def test_users_cannot_touch_each_others_expenses():
    owner, stranger = new_user(), new_user()
    expense = add_expense(owner)
    assert client.get("/expenses", headers=stranger).json() == []
    assert client.delete(f"/expenses/{expense['id']}", headers=stranger).status_code == 404
    assert len(client.get("/expenses", headers=owner).json()) == 1


def test_negative_amount_is_rejected():
    response = client.post("/expenses", headers=new_user(), json={"amount": "-5", "description": "bad"})
    assert response.status_code == 422


def test_budget_can_be_saved_and_updated():
    headers = new_user()
    client.put("/budget", headers=headers, json={"amount": "2000"})
    client.put("/budget", headers=headers, json={"amount": "3000"})
    assert float(client.get("/budget", headers=headers).json()["amount"]) == 3000
