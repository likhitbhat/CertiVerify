def test_user_registration(client):
    payload = {
        "email": "newstudent@certiverify.com",
        "password": "Password123!",
        "full_name": "New Student",
        "organization": "State University"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newstudent@certiverify.com"
    assert data["full_name"] == "New Student"
    assert "hashed_password" not in data

def test_duplicate_registration_fails(client):
    payload = {
        "email": "duplicate@certiverify.com",
        "password": "Password123!",
        "full_name": "First Attempt"
    }
    client.post("/api/v1/auth/register", json=payload)
    resp2 = client.post("/api/v1/auth/register", json=payload)
    assert resp2.status_code == 400
    assert "already exists" in resp2.json()["detail"]

def test_login_success(client, seed_test_data):
    response = client.post("/api/v1/auth/login", json={
        "email": "admin_test@certiverify.com",
        "password": "AdminPass123!"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "admin_test@certiverify.com"

def test_login_invalid_password(client, seed_test_data):
    response = client.post("/api/v1/auth/login", json={
        "email": "admin_test@certiverify.com",
        "password": "WrongPassword999!"
    })
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]

def test_rbac_admin_endpoint_protection(client, user_headers, admin_headers):
    # 1. Unauthenticated request -> 401
    resp_unauth = client.get("/api/v1/users")
    assert resp_unauth.status_code == 401

    # 2. Regular user request -> 403 Forbidden
    resp_forbidden = client.get("/api/v1/users", headers=user_headers)
    assert resp_forbidden.status_code == 403
    assert "privileges required" in resp_forbidden.json()["detail"]

    # 3. Admin request -> 200 OK
    resp_admin = client.get("/api/v1/users", headers=admin_headers)
    assert resp_admin.status_code == 200
    assert isinstance(resp_admin.json(), list)

