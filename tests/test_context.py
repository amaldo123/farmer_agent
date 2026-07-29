from tests.test_farmers import register_and_get_headers


def test_context_builder_with_missing_optional_tables(client):
    # Register farmer without soil info or crops
    headers = register_and_get_headers(client, phone="+251977777777", name="Context Farmer")

    resp = client.get("/farmers/me/context", headers=headers)
    assert resp.status_code == 200
    context = resp.json()

    # Check farmer section
    assert context["farmer"]["name"] == "Context Farmer"
    assert context["farmer"]["preferred_language"] == "am"

    # Location section
    assert context["location"]["region"] == "Amhara"

    # Soil section should be None (not made up defaults)
    assert context["soil"] is None

    # Weather section should be None (not fetched yet)
    assert context["weather"] is None

    # Empty lists for crops, history, questions
    assert context["current_crops"] == []
    assert context["crop_history_summary"] == []
    assert context["recent_questions"] == []


def test_full_context_builder_and_rule_suggestions(client):
    headers = register_and_get_headers(client, phone="+251988888888", name="Full Context Farmer")

    # Add active crop
    client.post("/farmers/me/crops", json={
        "crop_name": "Maize",
        "land_size": 2.0,
        "growth_stage": "ready to harvest"
    }, headers=headers)

    # Add crop history
    client.post("/farmers/me/crop-history", json={
        "crop_name": "Teff",
        "season_year": 2024,
        "yield_outcome": "good"
    }, headers=headers)

    # Add soil info
    client.put("/farmers/me/soil", json={
        "soil_type": "clay",
        "moisture_level": "waterlogged"
    }, headers=headers)

    # Add interaction question
    client.post("/farmers/me/interactions", json={
        "question_text": "When should I harvest my maize?"
    }, headers=headers)

    # Call /farmers/me/context
    resp = client.get("/farmers/me/context", headers=headers)
    assert resp.status_code == 200
    context = resp.json()

    assert context["farmer"]["name"] == "Full Context Farmer"
    assert len(context["current_crops"]) == 1
    assert context["current_crops"][0]["crop_name"] == "Maize"
    assert len(context["crop_history_summary"]) == 1
    assert context["soil"]["soil_type"] == "clay"
    assert context["soil"]["moisture_level"] == "waterlogged"
    assert context["recent_questions"] == ["When should I harvest my maize?"]

    # Rule-based suggestions check
    suggestions = context["rule_based_suggestions"]
    assert any("waterlogged" in s.lower() for s in suggestions)
    assert any("ready for harvest" in s.lower() for s in suggestions)
