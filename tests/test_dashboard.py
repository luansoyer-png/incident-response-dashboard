"""Automated API and security tests for Incident Response Dashboard."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_incidents.db"
    application = create_app(db_path=db_file, seed_demo=True)
    return TestClient(application)


def test_serves_dashboard_with_security_headers(tmp_path: Path):
    client = _make_client(tmp_path)
    r = client.get("/")
    assert r.status_code == 200
    assert "Incident Response Dashboard" in r.text
    assert "Content-Security-Policy" in r.headers
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"


def test_seeded_incidents_and_stats(tmp_path: Path):
    client = _make_client(tmp_path)
    stats = client.get("/api/stats").json()
    assert stats["total"] == 4
    assert stats["by_severity"]["CRITICAL"] == 1

    listed = client.get("/api/incidents").json()
    assert listed["count"] == 4


def test_create_filter_search_and_timeline_actions(tmp_path: Path):
    client = _make_client(tmp_path)

    # Create a new incident
    r_create = client.post(
        "/api/incidents",
        json={
            "title": "Acesso indevido detectado no portal de homologacao",
            "category": "Acesso não autorizado",
            "severity": "CRITICAL",
            "occurred_at": "2026-12-02T22:10",
            "assignee": "Luan Matos (SOC N1)",
            "description": "Sessao administrativa iniciada fora da janela de manutencao.",
            "evidence": "IP ficticio 203.0.113.77",
        },
    )
    assert r_create.status_code == 201
    created = r_create.json()
    inc_id = created["id"]

    # Search and filter
    r_search = client.get("/api/incidents", params={"q": "203.0.113.77", "severity": "CRITICAL"})
    assert r_search.status_code == 200
    assert r_search.json()["count"] == 1

    # Add response action
    r_act = client.post(
        f"/api/incidents/{inc_id}/actions",
        json={
            "action_type": "CONTAINMENT",
            "author": "Luan Matos (SOC N1)",
            "notes": "Sessoes revogadas e credenciais rotacionadas.",
        },
    )
    assert r_act.status_code == 201

    # Update status
    r_st = client.patch(
        f"/api/incidents/{inc_id}/status",
        json={"status": "CONTAINED", "author": "Luan Matos (SOC N1)", "notes": "Incidente contido."},
    )
    assert r_st.status_code == 200
    assert r_st.json()["status"] == "CONTAINED"

    # Detail timeline must contain CREATED + CONTAINMENT + STATUS_CHANGE
    detail = client.get(f"/api/incidents/{inc_id}").json()
    assert len(detail["timeline"]) == 3


def test_export_reports_json_and_csv(tmp_path: Path):
    client = _make_client(tmp_path)
    r_json = client.get("/api/reports/export", params={"format": "json"})
    assert r_json.status_code == 200
    assert r_json.json()["total_incidents"] == 4

    r_csv = client.get("/api/reports/export", params={"format": "csv"})
    assert r_csv.status_code == 200
    assert "INC-2026-0001" in r_csv.text


def test_rejects_invalid_category(tmp_path: Path):
    client = _make_client(tmp_path)
    r = client.post(
        "/api/incidents",
        json={
            "title": "Teste categoria invalida",
            "category": "Categoria Inexistente",
            "severity": "LOW",
            "occurred_at": "2026-12-02T10:00",
            "assignee": "SOC",
            "description": "Descricao valida para teste.",
        },
    )
    assert r.status_code == 422
