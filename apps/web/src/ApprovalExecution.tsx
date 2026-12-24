import { useState } from 'react'

type Props = {
  caseId?: string; slotId: string }

type Proposal = {
  proposal_id: string
  proposal: {
    option: {
      attraction_name: string
      starts_at: string
      ends_at: string
      party_size: number
      policy_references: string[]
    }
  }
}

type Execution = {
  status: string
  idempotent_replay: boolean
  booking: {
    booking_id: string
    slot_id: string
    party_size: number
  }
}

async function post(path: string, body: unknown) {
  const response = await fetch('/api/workflows' + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(20_000),
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : `Request failed (HTTP ${response.status}).`,
    )
  }
  return data
}

export default function ApprovalExecution({ slotId, caseId = "CASE-001" }: Props) {
  const [proposal, setProposal] = useState<Proposal | null>(null)
  const [reviewer, setReviewer] = useState('')
  const [consent, setConsent] = useState(false)
  const [approved, setApproved] = useState(false)
  const [simulateTimeout, setSimulateTimeout] = useState(true)
  const [requestId, setRequestId] = useState('')
  const [attempted, setAttempted] = useState(false)
  const [result, setResult] = useState<Execution | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function perform(action: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await action()
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Request failed.')
    } finally {
      setBusy(false)
    }
  }

  function prepare() {
    void perform(async () => {
      const saved = await post(`/cases/${caseId}/proposals`, { slot_id: slotId })
      setProposal(saved)
      setRequestId(crypto.randomUUID())
      setConsent(false)
      setApproved(false)
      setAttempted(false)
      setResult(null)
      setMessage('Exact proposal saved. Capacity has not been reserved.')
    })
  }

  function approve() {
    if (!proposal || !consent || !reviewer.trim()) return
    void perform(async () => {
      await post(`/proposals/${proposal.proposal_id}/approve`, {
        approved: true,
        reviewer_label: reviewer.trim(),
      })
      setApproved(true)
      setMessage('Approval recorded. The replacement has not executed yet.')
    })
  }

  function execute() {
    if (!proposal || !approved) return
    setAttempted(true)
    void perform(async () => {
      const saved = await post(`/proposals/${proposal.proposal_id}/execute`, {
        request_id: requestId,
        simulate_timeout_after_commit: simulateTimeout,
      })
      setResult(saved)
      setMessage(
        saved.idempotent_replay
          ? 'Saved result recovered. No additional booking or capacity decrement.'
          : 'Replacement committed and verified in the simulator.',
      )
    })
  }

  return (
    <section className="approval-execution" aria-label="Approve and execute replacement">
      {!proposal && (
        <button className="gold-button" disabled={busy} onClick={prepare}>
          Prepare exact replacement
        </button>
      )}

      {proposal && (
        <>
          <h4>Review saved proposal</h4>
          <dl>
            <div>
              <dt>Attraction</dt>
              <dd>{proposal.proposal.option.attraction_name}</dd>
            </div>
            <div>
              <dt>Guests</dt>
              <dd>{proposal.proposal.option.party_size}</dd>
            </div>
          </dl>
          <details className="evidence-details">
            <summary>Exact action and policy references</summary>
            <pre>{JSON.stringify(proposal.proposal.option, null, 2)}</pre>
          </details>

          {!approved && (
            <>
              <label className="reviewer-label">
                Reviewer label
                <input
                  value={reviewer}
                  maxLength={100}
                  disabled={busy}
                  onChange={(event) => setReviewer(event.target.value)}
                  placeholder="Your name"
                />
              </label>
              <label className="approval-choice">
                <input
                  type="checkbox"
                  checked={consent}
                  disabled={busy}
                  onChange={(event) => setConsent(event.target.checked)}
                />
                I reviewed this saved proposal and approve executing this
                replacement in the fictional park simulator.
              </label>
              <p className="muted">
                Reviewer labels are self-reported. Employee authentication
                is not implemented yet.
              </p>
              <button
                className="gold-button"
                disabled={busy || !consent || !reviewer.trim()}
                onClick={approve}
              >
                Record approval
              </button>
            </>
          )}

          {approved && !result && (
            <>
              <label className="approval-choice">
                <input
                  type="checkbox"
                  checked={simulateTimeout}
                  disabled={busy || attempted}
                  onChange={(event) => setSimulateTimeout(event.target.checked)}
                />
                Simulate a response timeout after the booking commits
              </label>
              <button className="gold-button" disabled={busy} onClick={execute}>
                {busy
                  ? 'Executing…'
                  : attempted
                    ? 'Recover using the same request ID'
                    : 'Execute approved replacement'}
              </button>
              {attempted && (
                <p className="muted">
                  A failed response does not establish that the booking failed.
                  Recover the result before taking another action.
                </p>
              )}
            </>
          )}

          <p className="muted">Proposal: {proposal.proposal_id}</p>
          {attempted && <p className="muted">Request: {requestId}</p>}
        </>
      )}

      {busy && <p role="status">Saving or verifying the simulator transaction…</p>}
      {error && <p role="alert" className="investigation-error">{error}</p>}
      {message && <p role="status" className="preview-message">{message}</p>}

      {result && (
        <div className="booking-confirmation">
          <p className="eyebrow">BOOKING VERIFIED</p>
          <h4>Replacement confirmed</h4>
          <p>Confirmation: <strong>{result.booking.booking_id}</strong></p>
          <p>{result.booking.party_size} guests · Slot {result.booking.slot_id}</p>
          <p>
            {result.idempotent_replay
              ? 'Recovered the existing booking; no duplicate created.'
              : 'Booking and capacity change committed together.'}
          </p>
          <p className="muted">
            Fictional park transaction. No real reservations, refunds, or messages.
          </p>
        </div>
      )}
    </section>
  )
}

