"""Deterministic investigation. No model call or booking mutation."""

from services.api.availability import check_availability, timestamp


def investigate(case, slots, policy):
    now = timestamp(case["simulation_time"])
    booking = case["affected_booking"]

    policy_valid = (
        policy.get("fictional") is True
        and policy.get("policy_id") == "LV-RECOVERY-001"
        and policy.get("version") == 1
        and timestamp(policy["effective_from"])
        <= now
        < timestamp(policy["effective_until"])
    )

    booking_eligible = (
        booking["status"] == "cancelled"
        and type(booking["paid_amount_cents"]) is int
        and booking["paid_amount_cents"] > 0
        and booking["party_size"] == case["guest"]["party_size"]
    )

    availability = check_availability(case, slots)
    compatible = [
        slot for slot in availability["slots"]
        if slot["schedule_compatible"]
        and slot["attraction_id"] != booking["attraction_id"]
    ]

    options = []
    if policy_valid and booking_eligible:
        for slot in sorted(compatible, key=lambda item: timestamp(item["starts_at"])):
            options.append({
                "action": "replace_attraction",
                "original_booking_id": booking["booking_id"],
                "slot_id": slot["slot_id"],
                "attraction_name": slot["attraction_name"],
                "starts_at": slot["starts_at"],
                "ends_at": slot["ends_at"],
                "party_size": case["guest"]["party_size"],
                "policy_references": [
                    f'{policy["policy_id"]}:v{policy["version"]}:R1',
                    f'{policy["policy_id"]}:v{policy["version"]}:R2',
                    f'{policy["policy_id"]}:v{policy["version"]}:R3',
                ],
            })

    reasons = []
    if not policy_valid:
        reasons.append("A supported policy version is not effective at the simulation time.")
    if not booking_eligible:
        reasons.append("The booking does not meet replacement eligibility rules.")
    if not compatible:
        reasons.append("No compatible alternative has enough capacity.")

    return {
        "case_id": case["case_id"],
        "mode": "deterministic",
        "status": "options_ready" if options else "needs_human_review",
        "summary": (
            "Replacement options passed fictional policy and schedule checks. "
            "No capacity is reserved; employee approval is still required."
            if options else
            "No supported replacement is ready. Escalate for human review."
        ),
        "reasons": reasons,
        "options": options,
        "policy": policy,
        "availability": availability,
        "preserved_reservations": case["existing_reservations"],
        "evidence": {
            "booking": booking,
            "party_size": case["guest"]["party_size"],
            "simulation_time": case["simulation_time"],
        },
        "checks": [
            {
                "name": "Cancelled prepaid booking eligibility",
                "passed": booking_eligible,
            },
            {
                "name": "Supported policy version and effective dates",
                "passed": policy_valid,
            },
            {
                "name": "Compatible alternative schedule and capacity",
                "passed": bool(compatible),
            },
        ],
        "approval_required": True,
        "booking_changes_made": False,
        "capacity_reserved": False,
        "external_action_taken": False,
    }
