def register_and_get_headers(client, phone="+251922222222", name="Taye"):
    reg_payload = {
        "phone_number": phone,
        "password": "password123",
        "name": name,
        "preferred_language": "am",
        "region": "Amhara",
        "city_or_woreda": "Bahir Dar"
    }
    client.post("/auth/register", json=reg_payload)
    login_resp = client.post("/auth/login", json={"phone_number": phone, "password": "password123"})
    access_token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


def test_farmer_profile_and_sub_resources(client):
    headers = register_and_get_headers(client)

    # GET /farmers/me
    resp = client.get("/farmers/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Taye"

    # PUT /farmers/me
    resp_update = client.put("/farmers/me", json={"name": "Taye Wolde", "preferred_language": "en"}, headers=headers)
    assert resp_update.status_code == 200
    assert resp_update.json()["name"] == "Taye Wolde"
    assert resp_update.json()["preferred_language"] == "en"

    # PUT /farmers/me/location
    resp_loc = client.put("/farmers/me/location", json={"city_or_woreda": "Gondar", "latitude": 12.6, "longitude": 37.46}, headers=headers)
    assert resp_loc.status_code == 200
    assert resp_loc.json()["city_or_woreda"] == "Gondar"
    assert resp_loc.json()["latitude"] == 12.6

    # PUT /farmers/me/soil
    resp_soil = client.put("/farmers/me/soil", json={"soil_type": "loamy", "ph_level": 6.5, "moisture_level": "moist"}, headers=headers)
    assert resp_soil.status_code == 200
    assert resp_soil.json()["soil_type"] == "loamy"
    assert resp_soil.json()["ph_level"] == 6.5
