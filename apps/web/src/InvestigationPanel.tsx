import { useState } from 'react'
import ApprovalExecution from './ApprovalExecution'

type Investigation = {
  status: string
  summary: string
  reasons: string[]
  options: {
    slot_id: string
    attraction_name: string
    starts_at: string
    ends_at: string
    party_size: number
    policy_references: string[]
  }[]
  checks: { name: string; passed: boolean }[]
  policy: {
    policy_id: string
    version: number
    title: string
    rules: { id: string; text: string }[]
  }
  availability: {
    slots: {
      slot_id: string
      attraction_name: string
      schedule_compatible: boolean
      reasons: string[]
    }[]
  }
}

function time(value: string) {
  return new Intl.DateTimeFormat('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    timeZone: 'America/New_York',
  }).format(new Date(value))
}

export default function InvestigationPanel() {
  const [result, setResult] = useState<Investigation | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function investigate() {
    if (busy) return
    setBusy(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch('/api/workflows/cases/CASE-001/investigate', {
        method: 'POST',
        signal: AbortSignal.timeout(15_000),
      })
      if (!response.ok) {
        throw new Error(`Investigation failed (HTTP ${response.status}).`)
      }
      setResult(await response.json())
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Investigation failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="investigation-panel" aria-label="Guest investigation">
      <button className="gold-button" disabled={busy} onClick={investigate}>
        {busy ? 'Checking policy and availability…' : 'Investigate Birthday Rescue'}
      </button>
      <p className="muted">
        Runs deterministic checks against fictional systems.
        Investigation is read-only. Booking changes require separate approval and execution.
      </p>
      {busy && <p role="status">Lumi is retrieving the investigation result…</p>}
      {error && <p className="investigation-error" role="alert">{error}</p>}

      {result && (
        <div className="investigation-result">
          <p className="eyebrow">
            {result.status === 'options_ready'
              ? 'OPTIONS READY FOR REVIEW'
              : 'HUMAN REVIEW REQUIRED'}
          </p>
          <p className="case-description" role="status">{result.summary}</p>

          <div className="completed-checks">
            {result.checks.map((check) => (
              <div key={check.name}>
                <span className={check.passed ? 'check-pass' : 'check-review'}>
                  {check.passed ? '✓' : '!'}
                </span>
                <span>{check.name}</span>
              </div>
            ))}
          </div>

          {result.reasons.length > 0 && (
            <ul className="muted">
              {result.reasons.map((reason) => <li key={reason}>{reason}</li>)}
            </ul>
          )}

          {result.options.map((option) => (
            <article className="replacement-option" key={option.slot_id}>
              <span className="status">Proposed replacement</span>
              <h4>{option.attraction_name}</h4>
              <p>
                {time(option.starts_at)}–{time(option.ends_at)}
                {' · '}{option.party_size} guests · Park local time
              </p>
              <p className="muted">
                Policy references: {option.policy_references.join(', ')}
              </p>
              <ApprovalExecution slotId={option.slot_id} />
            </article>
          ))}

          <details className="evidence-details">
            <summary>Inspect fictional policy evidence</summary>
            <p className="muted">
              {result.policy.policy_id} · Version {result.policy.version}
              {' · '}{result.policy.title}
            </p>
            {result.policy.rules.map((rule) => (
              <p className="muted" key={rule.id}>
                <strong>{rule.id}</strong> — {rule.text}
              </p>
            ))}
          </details>

          <details className="evidence-details">
            <summary>Why other alternatives were excluded</summary>
            {result.availability.slots
              .filter((slot) => !slot.schedule_compatible)
              .map((slot) => (
                <div key={slot.slot_id}>
                  <h4>{slot.attraction_name}</h4>
                  <ul className="muted">
                    {slot.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                  </ul>
                </div>
              ))}
          </details>
        </div>
      )}
    </section>
  )
}
