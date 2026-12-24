from copy import deepcopy
import json

from fastapi.testclient import TestClient

from services.api.investigation import investigate
from services.api.main import ROOT, app


def inputs():
    return tuple(
        json.loads((ROOT / "fixtures" / filename).read_text())
        for filename in [
            "birthday_rescue.json",
            "attraction_slots.json",
            "recovery_policy.json",
        ]
    )


def test_supported_replacement_with_evidence_and_no_mutation():
    case, slots, policy = inputs()
    original = deepcopy((case, slots, policy))
    result = investigate(case, slots, policy)

    assert result["status"] == "options_ready"
    assert [option["slot_id"] for option in result["options"]] == ["SLOT-001"]
    assert result["options"][0]["party_size"] == 4
    assert result["options"][0]["policy_references"] == [
        "LV-RECOVERY-001:v1:R1",
        "LV-RECOVERY-001:v1:R2",
        "LV-RECOVERY-001:v1:R3",
    ]
    assert result["preserved_reservations"] == case["existing_reservations"]
    assert result["approval_required"] is True
    assert result["capacity_reserved"] is False
    assert result["booking_changes_made"] is False
    assert (case, slots, policy) == original


def test_expired_policy_prevents_options():
    case, slots, policy = inputs()
    policy["effective_until"] = case["simulation_time"]
    assert investigate(case, slots, policy)["options"] == []


def test_unpaid_booking_prevents_options():
    case, slots, policy = inputs()
    case["affected_booking"]["paid_amount_cents"] = 0
    assert investigate(case, slots, policy)["options"] == []


def test_party_mismatch_prevents_options():
    case, slots, policy = inputs()
    case["affected_booking"]["party_size"] = 2
    assert investigate(case, slots, policy)["options"] == []


def test_no_capacity_escalates():
    case, slots, policy = inputs()
    for slot in slots:
        slot["remaining_capacity"] = 0
    result = investigate(case, slots, policy)
    assert result["status"] == "needs_human_review"
    assert result["options"] == []


def test_investigation_endpoint():
    with TestClient(app) as client:
        response = client.post("/cases/CASE-001/investigate")
        assert response.status_code == 200
        assert response.json()["status"] == "options_ready"
        assert client.post("/cases/UNKNOWN/investigate").status_code == 404
