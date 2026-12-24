"""Initialize the simulator without overwriting existing bookings or capacity."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from psycopg.types.json import Jsonb
from services.api.database import connect

case = json.loads((ROOT / "fixtures/birthday_rescue.json").read_text())
slots = json.loads((ROOT / "fixtures/attraction_slots.json").read_text())

with connect() as conn:
    conn.execute((ROOT / "services/api/schema.sql").read_text())

    conn.execute(
        """
        INSERT INTO guest_cases (case_id, case_data)
        VALUES (%s, %s)
        ON CONFLICT (case_id) DO NOTHING
        """,
        (case["case_id"], Jsonb(case)),
    )

    for slot in slots:
        conn.execute(
            """
            INSERT INTO attraction_slots (
                slot_id, attraction_id, attraction_name,
                starts_at, ends_at, remaining_capacity, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (slot_id) DO NOTHING
            """,
            (
                slot["slot_id"],
                slot["attraction_id"],
                slot["attraction_name"],
                slot["starts_at"],
                slot["ends_at"],
                slot["remaining_capacity"],
                slot["status"],
            ),
        )

print("PASS — Simulator database initialized.")
print("Existing capacity, approvals, and bookings were preserved.")
