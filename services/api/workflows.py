"""Durable, transactional execution in the fictional park simulator."""

import json
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb

from services.api.database import ROOT, connect
from services.api.investigation import investigate

router = APIRouter(prefix="/workflows", tags=["Simulator workflows"])


class ProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    slot_id: str = Field(min_length=1, max_length=100)


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    approved: bool
    reviewer_label: str = Field(min_length=1, max_length=100)


class ExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: str
    simulate_timeout_after_commit: bool = False


def policy():
    return json.loads(
        (ROOT / "fixtures/recovery_policy.json").read_text(encoding="utf-8")
    )


def slots_from_db(conn, case=None):
    rows = conn.execute(
        "SELECT * FROM attraction_slots ORDER BY slot_id"
    ).fetchall()
    if case and case.get("_demo_slot_ids"):
        rows = [r for r in rows if r["slot_id"] in case["_demo_slot_ids"]]
    elif case:
        rows = [r for r in rows if r["slot_id"].startswith("SLOT-")]
    return [
        {
            **row,
            "starts_at": row["starts_at"].isoformat(),
            "ends_at": row["ends_at"].isoformat(),
        }
        for row in rows
    ]


def case_from_db(conn, case_id, lock=False):
    query = "SELECT case_data FROM guest_cases WHERE case_id = %s"
    if lock:
        query += " FOR UPDATE"
    row = conn.execute(query, (case_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Case not found.")
    return row["case_data"]


def compatible_option(case, slots, current_policy, slot_id):
    result = investigate(case, slots, current_policy)
    option = next(
        (item for item in result["options"] if item["slot_id"] == slot_id),
        None,
    )
    if option is None:
        raise HTTPException(
            409, "This replacement is not eligible. Investigate again."
        )
    return option


def public_booking(row):
    return {
        "booking_id": str(row["booking_id"]),
        "case_id": row["case_id"],
        "original_booking_id": row["original_booking_id"],
        "slot_id": row["slot_id"],
        "proposal_id": str(row["proposal_id"]),
        "approval_id": str(row["approval_id"]),
        "party_size": row["party_size"],
        "created_at": row["created_at"].isoformat(),
    }


@router.post("/cases/{case_id}/investigate")
def investigate_current_state(case_id: str):
    with connect() as conn:
        case = case_from_db(conn, case_id)
        slots = slots_from_db(conn, case)
        result = investigate(case, slots, policy())
        booking = conn.execute(
            "SELECT * FROM replacement_bookings WHERE case_id = %s",
            (case_id,),
        ).fetchone()

    if booking:
        result["status"] = "already_resolved"
        result["summary"] = "A replacement booking already exists for this case."
        result["options"] = []
        result["existing_booking"] = public_booking(booking)

    result["inventory_source"] = "postgresql_simulator"
    return result


@router.post("/cases/{case_id}/proposals")
def create_proposal(case_id: str, request: ProposalRequest):
    with connect() as conn:
        case = case_from_db(conn, case_id, lock=True)

        existing = conn.execute(
            "SELECT booking_id FROM replacement_bookings WHERE case_id = %s",
            (case_id,),
        ).fetchone()
        if existing:
            raise HTTPException(409, "This case already has a replacement booking.")

        slots = slots_from_db(conn, case)
        current_policy = policy()
        option = compatible_option(
            case, slots, current_policy, request.slot_id
        )
        slot = next(item for item in slots if item["slot_id"] == request.slot_id)

        snapshot = {
            "option": option,
            "slot_version": slot["version"],
            "case_snapshot": case,
            "policy_snapshot": current_policy,
            "review_notice": (
                "Approval authorizes this specific fictional replacement. "
                "Reviewer identity is self-reported in this local demo."
            ),
        }
        proposal_id = uuid4()
        conn.execute(
            """
            INSERT INTO recovery_proposals
                (proposal_id, case_id, slot_id, proposal_data)
            VALUES (%s, %s, %s, %s)
            """,
            (proposal_id, case_id, request.slot_id, Jsonb(snapshot)),
        )

    return {
        "proposal_id": str(proposal_id),
        "proposal": snapshot,
        "approved": False,
        "capacity_reserved": False,
    }


@router.post("/proposals/{proposal_id}/approve")
def approve_proposal(proposal_id: UUID, request: ApprovalRequest):
    if not request.approved:
        raise HTTPException(400, "Explicit approval is required.")

    reviewer = request.reviewer_label.strip()
    if not reviewer:
        raise HTTPException(422, "Reviewer label must not be blank.")

    with connect() as conn:
        proposal = conn.execute(
            """
            SELECT * FROM recovery_proposals
            WHERE proposal_id = %s FOR UPDATE
            """,
            (proposal_id,),
        ).fetchone()
        if proposal is None:
            raise HTTPException(404, "Proposal not found.")

        approval = conn.execute(
            "SELECT * FROM proposal_approvals WHERE proposal_id = %s",
            (proposal_id,),
        ).fetchone()

        if approval is None:
            approval = conn.execute(
                """
                INSERT INTO proposal_approvals
                    (approval_id, proposal_id, reviewer_label)
                VALUES (%s, %s, %s)
                RETURNING *
                """,
                (uuid4(), proposal_id, reviewer),
            ).fetchone()

    return {
        "approval_id": str(approval["approval_id"]),
        "proposal_id": str(proposal_id),
        "reviewer_label": approval["reviewer_label"],
        "approved_at": approval["approved_at"].isoformat(),
        "scope": "execute_exact_simulated_replacement",
        "reviewer_authenticated": False,
        "booking_changes_made": False,
    }


def execute_transaction(proposal_id, request_id):
    with connect() as conn:
        proposal = conn.execute(
            "SELECT * FROM recovery_proposals WHERE proposal_id = %s",
            (proposal_id,),
        ).fetchone()
        if proposal is None:
            raise HTTPException(404, "Proposal not found.")

        # Serialize all replacement attempts for this case.
        case = case_from_db(conn, proposal["case_id"], lock=True)

        prior = conn.execute(
            "SELECT * FROM execution_results WHERE request_id = %s",
            (request_id,),
        ).fetchone()
        if prior:
            if prior["proposal_id"] != proposal_id:
                raise HTTPException(409, "Request ID belongs to another proposal.")
            return {**prior["result_data"], "idempotent_replay": True, "capacity_decremented_now": False, "duplicate_prevented": True}

        approval = conn.execute(
            "SELECT * FROM proposal_approvals WHERE proposal_id = %s",
            (proposal_id,),
        ).fetchone()
        if approval is None:
            raise HTTPException(409, "Approve this proposal before execution.")

        existing = conn.execute(
            "SELECT * FROM replacement_bookings WHERE case_id = %s",
            (proposal["case_id"],),
        ).fetchone()
        if existing:
            if existing["proposal_id"] != proposal_id:
                raise HTTPException(
                    409, "Another proposal already resolved this case."
                )
            result = {
                "status": "verified",
                "booking": public_booking(existing),
                "capacity_decremented_now": False,
                "duplicate_prevented": True,
                "external_action_taken": False,
            }
            conn.execute(
                """
                INSERT INTO execution_results
                    (request_id, proposal_id, result_data)
                VALUES (%s, %s, %s)
                """,
                (request_id, proposal_id, Jsonb(result)),
            )
            return {**result, "idempotent_replay": True}

        # Protect capacity against concurrent cases using the same slot.
        slot = conn.execute(
            "SELECT * FROM attraction_slots WHERE slot_id = %s FOR UPDATE",
            (proposal["slot_id"],),
        ).fetchone()
        if slot is None:
            raise HTTPException(409, "Replacement slot no longer exists.")

        snapshot = proposal["proposal_data"]
        current_policy = policy()

        if (
            case != snapshot["case_snapshot"]
            or current_policy != snapshot["policy_snapshot"]
            or slot["version"] != snapshot["slot_version"]
        ):
            raise HTTPException(
                409, "Proposal is stale. Investigate and approve a new proposal."
            )

        option = compatible_option(
            case, slots_from_db(conn, case), current_policy, proposal["slot_id"]
        )
        if option != snapshot["option"]:
            raise HTTPException(409, "Replacement details changed; review again.")

        party_size = option["party_size"]
        updated = conn.execute(
            """
            UPDATE attraction_slots
            SET remaining_capacity = remaining_capacity - %s,
                version = version + 1
            WHERE slot_id = %s
              AND status = 'open'
              AND remaining_capacity >= %s
              AND version = %s
            RETURNING remaining_capacity
            """,
            (
                party_size, proposal["slot_id"],
                party_size, snapshot["slot_version"],
            ),
        ).fetchone()
        if updated is None:
            raise HTTPException(409, "Capacity changed; no booking was created.")

        booking = conn.execute(
            """
            INSERT INTO replacement_bookings (
                booking_id, case_id, original_booking_id,
                slot_id, proposal_id, approval_id, party_size
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                uuid4(), proposal["case_id"], option["original_booking_id"],
                proposal["slot_id"], proposal_id,
                approval["approval_id"], party_size,
            ),
        ).fetchone()

        verified = conn.execute(
            """
            SELECT booking_id FROM replacement_bookings
            WHERE booking_id = %s AND slot_id = %s AND party_size = %s
            """,
            (booking["booking_id"], proposal["slot_id"], party_size),
        ).fetchone()
        if verified is None:
            raise RuntimeError("Booking verification failed; transaction rolled back.")

        result = {
            "status": "verified",
            "booking": public_booking(booking),
            "remaining_capacity_after_booking": updated["remaining_capacity"],
            "preserved_reservations": case["existing_reservations"],
            "capacity_decremented_now": True,
            "duplicate_prevented": False,
            "external_action_taken": False,
        }
        conn.execute(
            """
            INSERT INTO execution_results
                (request_id, proposal_id, result_data)
            VALUES (%s, %s, %s)
            """,
            (request_id, proposal_id, Jsonb(result)),
        )

    # Database context has committed before a successful response is returned.
    return {**result, "idempotent_replay": False}


@router.post("/proposals/{proposal_id}/execute")
def execute_proposal(proposal_id: UUID, request: ExecutionRequest):
    try:
        request_id = UUID(request.request_id)
    except ValueError:
        raise HTTPException(422, "request_id must be a UUID.") from None

    result = execute_transaction(proposal_id, request_id)

    if request.simulate_timeout_after_commit and not result["idempotent_replay"]:
        raise HTTPException(
            504,
            "Simulated response timeout after commit. "
            "Retry with the SAME request_id to recover the saved result.",
        )

    return result


@router.get("/cases/{case_id}/bookings")
def case_bookings(case_id: str):
    with connect() as conn:
        case = case_from_db(conn, case_id)
        bookings = conn.execute(
            "SELECT * FROM replacement_bookings WHERE case_id = %s",
            (case_id,),
        ).fetchall()

    return {
        "case_id": case_id,
        "replacement_bookings": [public_booking(row) for row in bookings],
        "preserved_reservations": case["existing_reservations"],
        "environment": "simulator",
    }

