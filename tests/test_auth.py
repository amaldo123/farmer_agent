def test_register_and_login(client):
    # 1. Register a new farmer
    reg_payload = {
        "phone_number": "+251911111111",
        "password": "secretpassword123",
        "name": "Bekele Tola",
        "preferred_language": "om",
        "region": "Oromia",
        "city_or_woreda": "Jimma",
        "latitude": 7.67,
        "longitude": 36.83
    }
    resp = client.post("/auth/register", json=reg_payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Bekele Tola"
    assert "farmer_id" in data

    # 2. Duplicate registration attempt should fail
    resp_dup = client.post("/auth/register", json=reg_payload)
    assert resp_dup.status_code == 400
    assert "already registered" in resp_dup.json()["detail"]

    # 3. Login with wrong password
    login_fail = client.post("/auth/login", json={
        "phone_number": "+251911111111",
        "password": "wrongpassword"
    })
    assert login_fail.status_code == 401

    # 4. Login with correct password
    login_ok = client.post("/auth/login", json={
        "phone_number": "+251911111111",
        "password": "secretpassword123"
    })
    assert login_ok.status_code == 200
    tokens = login_ok.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    # 5. Refresh token
    refresh_resp = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()

    # 6. Logout
    logout_resp = client.post("/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert logout_resp.status_code == 200

    # 7. Refresh token after logout should fail
    refresh_after_logout = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_after_logout.status_code == 401
