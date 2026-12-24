import { useEffect, useState } from 'react'

type GuestCaseData = {
  title?: string
  case_id: string
  synthetic: boolean
  simulation_time: string
  park: { name: string; timezone: string }
  guest: { display_name: string; party_size: number }
  complaint: string
  affected_booking: {
    attraction_name: string
    status: string
    paid_amount_cents: number
    currency: string
  }
  existing_reservations: {
    reservation_id: string
    kind: string
    name: string
    starts_at: string
    status: string
  }[]
}

export default function GuestCase({ caseId = "CASE-001" }: { caseId?: string }) {
  const [data, setData] = useState<GuestCaseData | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    async function load() {
      setError('')
      setData(null)
      const timer = window.setTimeout(() => controller.abort(), 10_000)

      try {
        const response = await fetch(caseId === 'CASE-001' ? '/api/cases/CASE-001' : `/api/demo/cases/${caseId}`,  {
          signal: controller.signal,
          cache: 'no-store',
        })
        if (!response.ok) {
          throw new Error(`Case request failed (HTTP ${response.status}).`)
        }

        const result: GuestCaseData = await response.json()
        if (active) setData(result)
      } catch {
        if (active) {
          setError('Could not load the case. Check that the API is running on port 8050.')
        }
      } finally {
        window.clearTimeout(timer)
      }
    }

    void load()
    return () => {
      active = false
      controller.abort()
    }
  }, [attempt, caseId])

  if (error) {
    return (
      <article className="card case-card">
        <h3>Case unavailable</h3>
        <p role="alert" className="muted">{error}</p>
        <button className="gold-button" onClick={() => setAttempt((n) => n + 1)}>
          Retry loading case
        </button>
      </article>
    )
  }

  if (!data) {
    return (
      <article className="card case-card" aria-busy="true">
        <p className="eyebrow">READING SIMULATOR DATA</p>
        <h3>Opening the guest case…</h3>
        <p className="muted" role="status">Retrieving booking and reservation details.</p>
      </article>
    )
  }

  const dinner = data.existing_reservations.find(
    (reservation) => reservation.kind === 'dining',
  )

  const dinnerTime = dinner
    ? new Intl.DateTimeFormat('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        timeZone: data.park.timezone,
      }).format(new Date(dinner.starts_at))
    : null

  const paidAmount = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: data.affected_booking.currency,
  }).format(data.affected_booking.paid_amount_cents / 100)

  return (
    <article className="card case-card">
      <div className="card-top">
        <span>{data.case_id}</span>
        <span className="status">{data.affected_booking.status}</span>
      </div>
      <h3>{data.title || "Birthday Rescue"}</h3>
      <p className="case-description">
        Booking and reservation details retrieved from the fictional park API.
      </p>
      <blockquote>{data.complaint}</blockquote>
      <dl>
        <div>
          <dt>Guest</dt>
          <dd>{data.guest.display_name} · Party of {data.guest.party_size}</dd>
        </div>
        <div>
          <dt>Attraction</dt>
          <dd>{data.affected_booking.attraction_name}</dd>
        </div>
        <div><dt>Prepaid amount</dt><dd>{paidAmount}</dd></div>
        <div>
          <dt>Preserve</dt>
          <dd>
            {dinner
              ? `${dinnerTime} · ${dinner.name} · ${dinner.status}`
              : 'No dining reservation recorded'}
          </dd>
        </div>
      </dl>
      <p className="muted">
        Synthetic case · Fixed simulation clock · Original incident details. Execution results appear in the workbench.
      </p>
    </article>
  )
}

