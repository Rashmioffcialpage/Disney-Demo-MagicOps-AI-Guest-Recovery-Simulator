import { useState } from 'react'
const guests = [
 ['birthday', 'Morgan Chen · Birthday Rescue'],
 ['no_replacement', 'Sofia Patel · No replacement available'],
 ['capacity', 'Jordan Rivera · Party capacity'],
 ['schedule', 'Avery Brooks · Itinerary conflict'],
 ['recovery', 'Taylor Kim · Timeout recovery'],
]
export default function DemoSelector({ onCase }: { onCase: (id: string) => void }) {
 const [selected, setSelected] = useState('birthday')
 const [busy, setBusy] = useState(false)
 const [error, setError] = useState('')
 async function start() {
  setBusy(true); setError('')
  try {
   const r = await fetch(`/api/demo/runs/${selected}`, { method: 'POST', signal: AbortSignal.timeout(15000) })
   if (!r.ok) throw new Error('Could not create demo run. Check API and database.')
   const data = await r.json(); onCase(data.case_id)
   sessionStorage.setItem('magicops-case', data.case_id)
  } catch(e) { setError(e instanceof Error ? e.message : 'Demo unavailable') }
  finally { setBusy(false) }
 }
 return <section className="card demo-selector">
  <label htmlFor="demo-guest">Choose a fictional guest</label>
  <select id="demo-guest" value={selected} disabled={busy} onChange={e => setSelected(e.target.value)}>
   {guests.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
  </select>
  <button className="gold-button" disabled={busy} onClick={start}>{busy ? 'Opening…' : 'Start fresh demo run'}</button>
  <p className="muted">Creates separate synthetic inventory and a new case. Previous bookings remain saved.</p>
  {error && <p role="alert">{error}</p>}
 </section>
}
