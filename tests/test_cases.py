from fastapi.testclient import TestClient

from services.api.main import app

client = TestClient(app)


def test_health_identifies_simulator():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["environment"] == "simulator"


def test_case_list():
    response = client.get("/cases")
    assert response.status_code == 200
    assert response.json()["cases"][0]["case_id"] == "CASE-001"


def test_case_contains_cancelled_booking_and_preserved_dinner():
    response = client.get("/cases/CASE-001")
    assert response.status_code == 200
    case = response.json()
    assert case["synthetic"] is True
    assert case["guest"]["party_size"] == 4
    assert case["affected_booking"]["status"] == "cancelled"
    assert case["affected_booking"]["paid_amount_cents"] == 16000
    dinner = case["existing_reservations"][0]
    assert dinner["status"] == "confirmed"
    assert dinner["starts_at"] == "2027-01-15T18:00:00-05:00"


def test_unknown_case():
    assert client.get("/cases/UNKNOWN").status_code == 404
