from copy import deepcopy
import json

import pytest
from fastapi.testclient import TestClient

from services.api.availability import check_availability
from services.api.main import ROOT, app


def inputs():
    case = json.loads((ROOT / "fixtures/birthday_rescue.json").read_text())
    slots = json.loads((ROOT / "fixtures/attraction_slots.json").read_text())
    return case, slots


def test_only_compatible_slot_is_available():
    case, slots = inputs()
    before = deepcopy((case, slots))
    result = check_availability(case, slots)

    compatible = [
        slot["slot_id"]
        for slot in result["slots"]
        if slot["schedule_compatible"]
    ]
    assert compatible == ["SLOT-001"]
    assert result["capacity_reserved"] is False
    assert result["policy_eligibility_checked"] is False
    assert (case, slots) == before


def test_dinner_conflict_is_explained():
    case, slots = inputs()
    result = check_availability(case, slots)
    assert any(
        "DINING-001" in reason
        for reason in result["slots"][1]["reasons"]
    )


def test_insufficient_capacity():
    case, slots = inputs()
    result = check_availability(case, slots)
    assert "Insufficient capacity for the entire party." in (
        result["slots"][2]["reasons"]
    )


def test_exact_transfer_buffer_is_allowed():
    case, slots = inputs()
    slots[0]["ends_at"] = "2027-01-15T17:30:00-05:00"
    assert check_availability(case, slots)["slots"][0]["schedule_compatible"]


def test_closed_slot_is_rejected():
    case, slots = inputs()
    slots[0]["status"] = "closed"
    assert not check_availability(case, slots)["slots"][0]["schedule_compatible"]


def test_started_slot_is_rejected():
    case, slots = inputs()
    case["simulation_time"] = slots[0]["starts_at"]
    assert not check_availability(case, slots)["slots"][0]["schedule_compatible"]


def test_checkout_buffer_is_enforced():
    case, slots = inputs()
    case["hotel"]["checkout_at"] = "2027-01-15T17:15:00-05:00"
    assert not check_availability(case, slots)["slots"][0]["schedule_compatible"]


def test_naive_timestamp_is_rejected():
    case, slots = inputs()
    slots[0]["starts_at"] = "2027-01-15T16:00:00"
    with pytest.raises(ValueError, match="timezone"):
        check_availability(case, slots)


def test_availability_api():
    with TestClient(app) as client:
        response = client.get("/cases/CASE-001/availability")
        assert response.status_code == 200
        assert len(response.json()["slots"]) == 3
        assert client.get("/cases/UNKNOWN/availability").status_code == 404
