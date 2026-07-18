"""Webapp shell + meta/demo endpoints."""


def test_meta_endpoint(client):
    body = client.get("/api/meta").json()
    assert body["success"] is True
    assert body["data"]["app"] == "CloudBill"
    assert body["data"]["demo_mode"] is False
    assert body["data"]["ai_enabled"] is False
    assert body["data"]["providers"] == ["aws", "azure", "gcp"]


def test_meta_reports_demo_mode(client, demo_mode):
    body = client.get("/api/meta").json()
    assert body["data"]["demo_mode"] is True


def test_providers_endpoint(client):
    body = client.get("/api/providers").json()
    assert body["success"] is True
    statuses = {p["name"]: p["status"] for p in body["data"]}
    assert statuses == {"aws": "ready", "gcp": "not_implemented", "azure": "not_implemented"}


def test_demo_reset_forbidden_outside_demo_mode(client):
    response = client.post("/api/demo/reset")
    assert response.status_code == 403
    assert response.json()["success"] is False


def test_demo_reset_in_demo_mode(client, demo_mode):
    response = client.post("/api/demo/reset")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["records_upserted"] > 0
    assert data["providers"] == ["aws", "azure", "gcp"]


def test_landing_page(client):
    html = client.get("/").text
    assert "Know" in html and "the bill went" in html  # hero thesis
    assert "Daily statement" in html                    # signature artifact
    assert 'href="/dashboard"' in html                  # CTA into the app


def test_all_pages_render(client):
    for path, marker in [
        ("/dashboard", "Daily cost by service"),
        ("/anomalies", "Day-over-day spikes"),
        ("/chat-ui", "chat-form"),
        ("/digest-ui", "Top cost drivers"),
        ("/providers", "How ingestion works"),
    ]:
        response = client.get(path)
        assert response.status_code == 200, path
        assert marker in response.text, path
        assert "CloudBill" in response.text


def test_nav_marks_active_page(client):
    html = client.get("/anomalies").text
    assert 'aria-current="page">Anomalies' in html
