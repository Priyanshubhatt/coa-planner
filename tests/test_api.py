from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from coa.api import app

client = TestClient(app)
EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def example_json():
    return yaml.safe_load(EXAMPLE.read_text())


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_scenarios_lists_the_example():
    response = client.get("/scenarios")
    assert response.status_code == 200
    names = [s["name"] for s in response.json()]
    assert "Example convoy" in names
    example = next(s for s in response.json() if s["name"] == "Example convoy")
    assert example["file"] == "example_convoy.yaml"
    assert "objective" in example["yaml"]


def test_analyze_returns_ranked_plans_and_explanation():
    response = client.post("/analyze", json=example_json())
    assert response.status_code == 200
    body = response.json()
    assert body["scenario"]["name"] == "Example convoy"
    assert 3 <= len(body["plans"]) <= 5
    best = body["plans"][0]
    assert best["name"] == "Hazard-avoiding shortest path"
    assert best["success_rate"] == 1.0
    assert best["path"][0] == [0, 0]
    assert best["path"][-1] == [9, 9]
    assert body["explanation"].startswith("Recommended:")
    rates = [p["success_rate"] for p in body["plans"]]
    assert rates == sorted(rates, reverse=True)


def test_analyze_is_deterministic():
    a = client.post("/analyze", json=example_json()).json()
    b = client.post("/analyze", json=example_json()).json()
    assert a == b


def test_invalid_scenario_gives_422_with_clear_message():
    data = example_json()
    data["objective"] = [20, 20]
    response = client.post("/analyze", json=data)
    assert response.status_code == 422
    assert "objective [20, 20] is outside the grid" in response.json()["detail"]


def test_non_object_body_gives_422():
    response = client.post("/analyze", json=[1, 2, 3])
    assert response.status_code == 422


def test_cors_allows_the_dev_server():
    response = client.options(
        "/analyze",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_sensitivity_endpoint():
    response = client.post("/sensitivity", json=example_json())
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 6  # 2 hazards x 2 directions + 2 time-limit changes
    assert {"assumption", "change", "new_winner", "winner_changed", "plans_moved"} <= set(rows[0])


def test_sensitivity_rejects_invalid_scenario():
    data = example_json()
    data["runs"] = 0
    assert client.post("/sensitivity", json=data).status_code == 422


def test_returned_scenario_can_be_sent_back():
    # The web page sends /analyze's "scenario" (with nulls filled in) to /sensitivity.
    returned = client.post("/analyze", json=example_json()).json()["scenario"]
    assert client.post("/sensitivity", json=returned).status_code == 200
    assert client.post("/analyze", json=returned).status_code == 200
