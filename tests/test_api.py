from datetime import date, timedelta

from tests.conftest import add_cost


def seed_costs(db):
    today = date.today()
    add_cost(db, "EC2", today - timedelta(days=2), 10.0)
    add_cost(db, "EC2", today - timedelta(days=1), 25.0)
    db.commit()


def test_health(client):
    body = client.get("/api/health").json()
    assert body == {"success": True, "data": {"status": "ok"}, "error": None, "meta": None}


def test_landing_serves_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "CloudBill" in response.text


def test_dashboard_serves_html(client):
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "CloudBill" in response.text


def test_daily_costs_envelope(client, db):
    seed_costs(db)
    body = client.get("/api/costs/daily?days=30").json()
    assert body["success"] is True
    assert body["meta"]["count"] == 2
    assert body["data"][0]["service"] == "EC2"


def test_costs_summary(client, db):
    seed_costs(db)
    body = client.get("/api/costs/summary").json()
    assert body["data"]["total"] == 35.0
    assert body["data"]["by_provider"] == [{"provider": "aws", "total": 35.0}]


def test_daily_costs_rejects_bad_days(client):
    response = client.get("/api/costs/daily?days=9999")
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert "days" in body["error"]


def test_chat_fallback_roundtrip(client, db):
    seed_costs(db)
    response = client.post("/chat", json={"question": "Why did my bill spike?"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["model"] == "fallback"
    assert "aws" in body["data"]["answer"]


def test_chat_rejects_empty_question(client):
    response = client.post("/chat", json={"question": ""})
    assert response.status_code == 422
    assert response.json()["success"] is False


def test_chat_rejects_missing_body(client):
    response = client.post("/chat", json={})
    assert response.status_code == 422
    assert response.json()["success"] is False


def test_ingest_unconfigured_provider_returns_501(client):
    # gcp has a live integration but no GCP_BILLING_TABLE configured in tests
    response = client.post("/api/ingest/gcp")
    assert response.status_code == 501
    body = response.json()
    assert body["success"] is False
    assert "not configured" in body["error"]
    assert "GCP_BILLING_TABLE" in body["error"]


def test_ingest_unknown_provider_returns_404(client):
    response = client.post("/api/ingest/oracle")
    assert response.status_code == 404
    assert "Unknown provider" in response.json()["error"]


def test_anomalies_empty(client):
    body = client.get("/api/anomalies").json()
    assert body["success"] is True
    assert body["data"] == []


def test_weekly_digest_endpoint(client, db):
    seed_costs(db)
    body = client.get("/api/digest/weekly").json()
    assert body["success"] is True
    assert body["data"]["narrative"]
    assert "period_start" in body["data"]
