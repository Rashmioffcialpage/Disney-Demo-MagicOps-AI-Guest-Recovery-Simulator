"""MagicOps AI: fictional guest recovery simulator."""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

ROOT = Path(__file__).resolve().parents[2]

app = FastAPI(
    title="MagicOps AI",
    version="0.1.0",
    description=(
        "Independent guest recovery prototype using fictional data "
        "and simulated enterprise systems. Not affiliated with Disney."
    ),
)


@app.get("/health")
def health():
    return {"status": "ok", "environment": "simulator"}


@app.get("/cases")
def list_cases():
    return {
        "cases": [
            {
                "case_id": "CASE-001",
                "title": "Birthday Rescue",
                "summary": "Cancelled attraction with an existing dinner reservation.",
                "synthetic": True,
            }
        ]
    }


@app.get("/cases/{case_id}")
def get_case(case_id: str):
    # Explicit lookup: user input never becomes a filesystem path.
    if case_id != "CASE-001":
        raise HTTPException(404, "Case not found.")

    path = ROOT / "fixtures/birthday_rescue.json"
    return json.loads(path.read_text(encoding="utf-8"))


from services.api.availability import check_availability


@app.get("/cases/{case_id}/availability")
def case_availability(case_id: str):
    case = get_case(case_id)
    slots_path = ROOT / "fixtures/attraction_slots.json"
    slots = json.loads(slots_path.read_text(encoding="utf-8"))
    return check_availability(case, slots)


from services.api.investigation import investigate


@app.post("/cases/{case_id}/investigate")
def investigate_case(case_id: str):
    case = get_case(case_id)
    slots = json.loads(
        (ROOT / "fixtures/attraction_slots.json").read_text(encoding="utf-8")
    )
    policy = json.loads(
        (ROOT / "fixtures/recovery_policy.json").read_text(encoding="utf-8")
    )
    return investigate(case, slots, policy)


from services.api.workflows import router as workflow_router

app.include_router(workflow_router)


from services.api.demo import router as demo_router
app.include_router(demo_router)
from services.api.lumi import router as lumi_router
app.include_router(lumi_router)
