from tests.test_farmers import register_and_get_headers


def test_crops_crud_and_isolation(client):
    headers_farmer1 = register_and_get_headers(client, phone="+251933333333", name="Farmer One")
    headers_farmer2 = register_and_get_headers(client, phone="+251944444444", name="Farmer Two")

    # Farmer 1 creates a crop
    crop_payload = {
        "crop_name": "Maize",
        "land_size": 2.5,
        "growth_stage": "growing"
    }
    resp = client.post("/farmers/me/crops", json=crop_payload, headers=headers_farmer1)
    assert resp.status_code == 201
    crop1_id = resp.json()["id"]

    # Farmer 1 lists crops
    resp_list = client.get("/farmers/me/crops", headers=headers_farmer1)
    assert resp_list.status_code == 200
    assert len(resp_list.json()) == 1
    assert resp_list.json()[0]["crop_name"] == "Maize"

    # Farmer 2 lists crops -> should be empty
    resp_list2 = client.get("/farmers/me/crops", headers=headers_farmer2)
    assert resp_list2.status_code == 200
    assert len(resp_list2.json()) == 0

    # Farmer 2 tries to update Farmer 1's crop -> 404
    resp_cross_update = client.put(f"/crops/{crop1_id}", json={"land_size": 5.0}, headers=headers_farmer2)
    assert resp_cross_update.status_code == 404

    # Farmer 1 updates crop
    resp_update = client.put(f"/crops/{crop1_id}", json={"land_size": 3.0}, headers=headers_farmer1)
    assert resp_update.status_code == 200
    assert resp_update.json()["land_size"] == 3.0

    # Farmer 1 deletes crop
    resp_del = client.delete(f"/crops/{crop1_id}", headers=headers_farmer1)
    assert resp_del.status_code == 204


def test_crop_history(client):
    headers = register_and_get_headers(client, phone="+251955555555", name="History Farmer")

    history_payload = {
        "crop_name": "Teff",
        "season_year": 2025,
        "yield_outcome": "poor",
        "notes": "lost half to flooding"
    }
    resp = client.post("/farmers/me/crop-history", json=history_payload, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["yield_outcome"] == "poor"

    resp_list = client.get("/farmers/me/crop-history", headers=headers)
    assert resp_list.status_code == 200
    assert len(resp_list.json()) == 1
    assert resp_list.json()[0]["notes"] == "lost half to flooding"
