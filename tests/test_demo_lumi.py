import pytest
from services.api.demo import build_run
from services.api.lumi import retrieve, validate_explanation
from services.api.workflows import policy
from services.api.investigation import investigate


def test_isolated_runs_have_distinct_inventory_and_bookings():
    a, slots_a = build_run('birthday')
    b, slots_b = build_run('birthday')
    assert a['case_id'] != b['case_id']
    assert a['affected_booking']['booking_id'] != b['affected_booking']['booking_id']
    assert not set(a['_demo_slot_ids']) & set(b['_demo_slot_ids'])
    assert len(slots_a) == len(slots_b) == 3


@pytest.mark.parametrize('scenario,expected', [('birthday',True), ('recovery',True), ('capacity',False), ('schedule',False), ('no_replacement',False)])
def test_scenarios_have_expected_eligibility(scenario, expected):
    case, slots = build_run(scenario)
    assert bool(investigate(case, slots, policy())['options']) is expected


def test_retrieval_returns_real_versioned_passages():
    hits = retrieve('birthday compensation', policy())
    assert hits
    assert any(c['citation_id'].endswith(':R4') for c in hits)
    assert retrieve('zzzznonexistent', policy()) == []


def test_hallucinated_action_and_citation_rejected():
    hits = retrieve('replacement', policy())
    raw = dict(summary='Review required', recommended_slot_id='invented', citation_ids=[hits[0]['citation_id']])
    with pytest.raises(ValueError):
        validate_explanation(raw, [], hits)
    raw.update(recommended_slot_id=None, citation_ids=['fake'])
    with pytest.raises(ValueError):
        validate_explanation(raw, [], hits)


def test_gemini_failure_preserves_validated_evidence(monkeypatch):
    from services.api import lumi
    from contextlib import contextmanager
    @contextmanager
    def fake_connection():
        yield None
    case, slots = build_run('birthday')
    monkeypatch.setattr(lumi, 'connect', fake_connection)
    monkeypatch.setattr(lumi, 'case_from_db', lambda *args: case)
    monkeypatch.setattr(lumi, 'investigate_current_state', lambda _: investigate(case, slots, policy()))
    monkeypatch.setattr(lumi, 'generate', lambda *args: (_ for _ in ()).throw(ValueError('bad model')))
    result = lumi.investigate_with_lumi(case['case_id'], lumi.InvestigationRequest(mode='gemini'))
    assert result['ai_error']
    assert result['options']
    assert result['generation_mode'] == 'deterministic'
    assert result['trace'][-1]['outcome'] == 'error'
