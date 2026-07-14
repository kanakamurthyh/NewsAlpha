from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.services.pipeline import NewsAlphaPipeline


def test_demo_pipeline_produces_confirmed_and_rejected_signals() -> None:
    state = NewsAlphaPipeline().run_demo_ingestion()
    assert len(state.items) == 4
    assert len(state.events) == 4
    recommendations = {rec.ticker: rec.recommendation.value for rec in state.recommendations}
    assert recommendations["RELIANCE"] in {"BUY", "WATCH_BULLISH"}
    assert "NO_TRADE" in recommendations.values()


def test_demo_pipeline_is_idempotent_and_has_stable_signal_ids() -> None:
    pipeline = NewsAlphaPipeline()
    first = pipeline.run_demo_ingestion()
    second = pipeline.run_demo_ingestion()
    assert len(first.recommendations) == len(second.recommendations) == 4
    assert [item.signal_id for item in first.recommendations] == [
        item.signal_id for item in second.recommendations
    ]


def test_api_health_and_signals() -> None:
    client = TestClient(create_app())
    assert client.get("/health").status_code == 200
    response = client.get("/api/v1/signals")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] >= 1
    assert "items" in payload
    signal_id = payload["items"][0]["signal_id"]
    assert client.get(f"/api/v1/signals/{signal_id}").status_code == 200


def test_api_repeated_ingestion_does_not_clear_state() -> None:
    client = TestClient(create_app())
    assert client.post("/api/v1/ingestion/run").json()["signals"] == 4
    assert client.post("/api/v1/signals/evaluate").json()["evaluated"] == 4
    assert client.get("/api/v1/signals").json()["total"] == 4
    metrics = client.get("/api/v1/metrics").json()
    assert metrics["pipeline_runs"] == 2
    assert metrics["recommendations"] == 8


def test_api_validates_orders_and_isolates_app_state() -> None:
    first = TestClient(create_app())
    second = TestClient(create_app())
    invalid = first.post(
        "/api/v1/paper/orders",
        json={"ticker": "RELIANCE", "side": "HOLD", "quantity": 1},
    )
    assert invalid.status_code == 422
    filled = first.post(
        "/api/v1/paper/orders",
        json={"ticker": "RELIANCE", "side": "BUY", "quantity": 1},
    )
    assert filled.status_code == 200
    assert first.get("/api/v1/portfolio").json()["positions"]
    assert second.get("/api/v1/portfolio").json()["positions"] == {}
