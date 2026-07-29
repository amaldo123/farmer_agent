from unittest.mock import patch, AsyncMock, MagicMock
from tests.test_farmers import register_and_get_headers


def test_weather_endpoint_and_caching(client):
    headers = register_and_get_headers(client, phone="+251966666666", name="Weather Farmer")

    # Mock external weather call
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "current_weather": {"temperature": 24.5, "weathercode": 61},
        "hourly": {
            "relative_humidity_2m": [75.0],
            "rain": [1.2]
        }
    }

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_resp):
        resp = client.get("/farmers/me/weather", headers=headers)
        assert resp.status_code == 200
        weather_data = resp.json()
        assert weather_data["temperature"] == 24.5
        assert weather_data["humidity"] == 75.0
        assert weather_data["rain_last_24h"] is True

    # Second call should use cached row from DB (httpx get should not be called again)
    with patch("httpx.AsyncClient.get", side_effect=Exception("Should not call API!")):
        resp_cached = client.get("/farmers/me/weather", headers=headers)
        assert resp_cached.status_code == 200
        cached_data = resp_cached.json()
        assert cached_data["temperature"] == 24.5
