import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path):
    app = create_app(tmp_path / "test_sakhimart.db")
    app.config.update(TESTING=True, SECRET_KEY="test-only-secret")
    with app.test_client() as test_client:
        yield test_client


def register(client, phone="9111111111", password="SakhiMart@2026", name="Asha"):
    return client.post(
        "/register",
        data={"name": name, "phone": phone, "password": password},
        follow_redirects=True,
    )


def login(client, phone="9111111111", password="SakhiMart@2026"):
    return client.post(
        "/login",
        data={"phone": phone, "password": password},
        follow_redirects=True,
    )


def test_health_and_home(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok"}
    home = client.get("/")
    assert home.status_code == 200
    assert b"SakhiMart" in home.data


def test_register_login_and_logout(client):
    response = register(client)
    assert response.status_code == 200
    assert b"Account created" in response.data
    response = login(client)
    assert response.status_code == 200
    assert b"Welcome, Asha" in response.data
    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"logged out" in response.data.lower()


def test_duplicate_phone_rejected(client):
    register(client)
    response = client.post(
        "/register",
        data={"name": "Another", "phone": "9111111111", "password": "SakhiMart@2026"},
    )
    assert response.status_code == 400
    assert b"already registered" in response.data


def test_invalid_registration_rejected(client):
    response = client.post(
        "/register",
        data={"name": "Asha", "phone": "123", "password": "short"},
    )
    assert response.status_code == 400


def test_wrong_password_rejected(client):
    register(client)
    response = client.post(
        "/login",
        data={"phone": "9111111111", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert b"Invalid phone number or password" in response.data


def test_product_and_savings_workflow(client):
    register(client)
    login(client)

    response = client.post(
        "/products",
        data={"name": "Handmade Bag", "price": "250.00", "stock": "4"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Handmade Bag" in response.data

    response = client.post(
        "/transactions",
        data={"kind": "deposit", "amount": "500", "note": "Weekly savings"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"500.00" in response.data

    response = client.post(
        "/transactions",
        data={"kind": "withdraw", "amount": "100", "note": "Test withdrawal"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"400.00" in response.data


def test_withdrawal_cannot_exceed_balance(client):
    register(client)
    login(client)
    response = client.post(
        "/transactions",
        data={"kind": "withdraw", "amount": "50", "note": "Too much"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Withdrawal exceeds available balance" in response.data


def test_product_requires_login(client):
    response = client.post(
        "/products",
        data={"name": "Anonymous item", "price": "10", "stock": "1"},
        follow_redirects=True,
    )
    assert b"Please login" in response.data


def test_product_rejects_overlong_name(client):
    register(client)
    login(client)
    response = client.post(
        "/products",
        data={"name": "x" * 101, "price": "10", "stock": "1"},
        follow_redirects=True,
    )
    assert b"100 characters or fewer" in response.data
    assert b"Product saved" not in response.data


def test_advisor_route(client):
    response = client.get("/advisor/")
    assert response.status_code == 200
    assert b"SakhiMart Business Advisor" in response.data
