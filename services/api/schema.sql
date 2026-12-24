CREATE TABLE IF NOT EXISTS guest_cases (
    case_id TEXT PRIMARY KEY,
    case_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS attraction_slots (
    slot_id TEXT PRIMARY KEY,
    attraction_id TEXT NOT NULL,
    attraction_name TEXT NOT NULL,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    remaining_capacity INTEGER NOT NULL CHECK (remaining_capacity >= 0),
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    CHECK (ends_at > starts_at)
);

CREATE TABLE IF NOT EXISTS recovery_proposals (
    proposal_id UUID PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES guest_cases(case_id),
    slot_id TEXT NOT NULL REFERENCES attraction_slots(slot_id),
    proposal_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS proposal_approvals (
    approval_id UUID PRIMARY KEY,
    proposal_id UUID NOT NULL UNIQUE REFERENCES recovery_proposals(proposal_id),
    reviewer_label TEXT NOT NULL CHECK (
        length(trim(reviewer_label)) BETWEEN 1 AND 100
    ),
    approved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS replacement_bookings (
    booking_id UUID PRIMARY KEY,
    case_id TEXT NOT NULL UNIQUE REFERENCES guest_cases(case_id),
    original_booking_id TEXT NOT NULL UNIQUE,
    slot_id TEXT NOT NULL REFERENCES attraction_slots(slot_id),
    proposal_id UUID NOT NULL UNIQUE REFERENCES recovery_proposals(proposal_id),
    approval_id UUID NOT NULL UNIQUE REFERENCES proposal_approvals(approval_id),
    party_size INTEGER NOT NULL CHECK (party_size > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS execution_results (
    request_id UUID PRIMARY KEY,
    proposal_id UUID NOT NULL REFERENCES recovery_proposals(proposal_id),
    result_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
