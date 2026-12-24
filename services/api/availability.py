"""Read-only schedule checks for the fictional park."""

from datetime import datetime, timedelta


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Schedule timestamps must include a timezone.")
    return result


def check_availability(case, slots):
    now = timestamp(case["simulation_time"])
    checkout = timestamp(case["hotel"]["checkout_at"])
    party_size = case["guest"]["party_size"]

    if type(party_size) is not int or party_size < 1:
        raise ValueError("Party size must be a positive integer.")

    # Fictional scheduling assumption, not a real park travel-time estimate.
    transfer_buffer = timedelta(minutes=30)
    results = []

    for slot in slots:
        start = timestamp(slot["starts_at"])
        end = timestamp(slot["ends_at"])
        capacity = slot["remaining_capacity"]

        if end <= start:
            raise ValueError("Slot end must be after its start.")
        if type(capacity) is not int or capacity < 0:
            raise ValueError("Remaining capacity must be a nonnegative integer.")

        reasons = []
        if slot["status"] != "open":
            reasons.append("Attraction slot is not open.")
        if capacity < party_size:
            reasons.append("Insufficient capacity for the entire party.")
        if start <= now:
            reasons.append("Slot has already started.")
        if end + transfer_buffer > checkout:
            reasons.append("Slot leaves insufficient time before checkout.")

        for reservation in case["existing_reservations"]:
            if reservation["status"] != "confirmed":
                continue

            reserved_start = timestamp(reservation["starts_at"])
            reserved_end = timestamp(reservation["ends_at"])
            if reserved_end <= reserved_start:
                raise ValueError("Reservation end must be after its start.")

            if (
                start < reserved_end + transfer_buffer
                and end + transfer_buffer > reserved_start
            ):
                reasons.append(
                    "Conflicts with confirmed reservation "
                    + reservation["reservation_id"]
                    + " or its 30-minute transfer buffer."
                )

        results.append({
            **slot,
            "schedule_compatible": not reasons,
            "reasons": reasons,
        })

    return {
        "case_id": case["case_id"],
        "source": "fictional_attraction_schedule",
        "checked_at": case["simulation_time"],
        "transfer_buffer_minutes": 30,
        "slots": results,
        "capacity_reserved": False,
        "policy_eligibility_checked": False,
        "booking_changes_made": False,
    }
