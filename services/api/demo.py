"""Isolated synthetic cases for repeatable demonstrations."""
from copy import deepcopy
import json
from uuid import uuid4
from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from services.api.database import ROOT, connect

router = APIRouter(prefix='/demo', tags=['Synthetic demonstrations'])
TEMPLATES = [
    ('birthday', 'Morgan Chen', 4, 'Birthday Rescue', 'Our prepaid attraction was cancelled. Preserve our 6 PM dinner; we are celebrating a birthday.'),
    ('no_replacement', 'Sofia Patel', 2, 'No available replacement', 'Our attraction was cancelled. We leave soon. Can you check whether any replacement fits?'),
    ('capacity', 'Jordan Rivera', 5, 'Keep our party together', 'Our attraction was cancelled. Please keep all five of us together.'),
    ('schedule', 'Avery Brooks', 3, 'Protect our itinerary', 'Our attraction was cancelled. We have an early dinner and need enough time to reach it.'),
    ('recovery', 'Taylor Kim', 4, 'Recover an uncertain booking', 'Our attraction was cancelled. Please arrange an alternative without creating duplicate bookings.'),
]


def build_run(template_id, run_id=None):
    template = next((t for t in TEMPLATES if t[0] == template_id), None)
    if template is None:
        raise HTTPException(404, 'Demo scenario not found.')
    key, name, party, title, complaint = template
    run_id = run_id or str(uuid4())
    case = json.loads((ROOT / 'fixtures/birthday_rescue.json').read_text())
    slots = json.loads((ROOT / 'fixtures/attraction_slots.json').read_text())
    case.update(case_id=f'DEMO-{run_id}', scenario=key, title=title, complaint=complaint)
    case['guest'].update(guest_id=f'GUEST-{run_id}', display_name=name, party_size=party)
    case['affected_booking'].update(booking_id=f'BOOK-{run_id}', party_size=party)
    case['existing_reservations'][0]['reservation_id'] = f'DINING-{run_id}'
    case['hotel']['reservation_id'] = f'HOTEL-{run_id}'
    for slot in slots:
        slot['slot_id'] = f'{run_id}-{slot["slot_id"]}'
    case['_demo_slot_ids'] = [s['slot_id'] for s in slots]
    if key == 'no_replacement':
        for slot in slots:
            slot['status'] = 'closed'
    if key == 'capacity':
        for slot in slots:
            slot['remaining_capacity'] = 2
    if key == 'schedule':
        case['existing_reservations'][0].update(starts_at='2027-01-15T16:30:00-05:00', ends_at='2027-01-15T18:30:00-05:00')
    return deepcopy(case), slots


@router.get('/templates')
def templates():
    return {'templates': [dict(template_id=t[0], guest=t[1], party_size=t[2], title=t[3]) for t in TEMPLATES]}


@router.post('/runs/{template_id}')
def create_run(template_id: str):
    case, slots = build_run(template_id)
    with connect() as conn:
        conn.execute('INSERT INTO guest_cases(case_id,case_data) VALUES (%s,%s)', (case['case_id'], Jsonb(case)))
        for s in slots:
            conn.execute('''INSERT INTO attraction_slots(slot_id,attraction_id,attraction_name,starts_at,ends_at,remaining_capacity,status)
                VALUES (%s,%s,%s,%s,%s,%s,%s)''', tuple(s[k] for k in ('slot_id','attraction_id','attraction_name','starts_at','ends_at','remaining_capacity','status')))
    return {'case_id': case['case_id'], 'case': case, 'synthetic': True}


@router.get('/cases/{case_id}')
def demo_case(case_id: str):
    from services.api.workflows import case_from_db
    with connect() as conn:
        return case_from_db(conn, case_id)
