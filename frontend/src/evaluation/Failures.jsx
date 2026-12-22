import { useResource, pretty } from './data'
import { useState } from 'react'
import { Resource } from './shared'

export default function Failures() {
  const state = useResource('failures')
  return <Resource state={state}>{rows => <History rows={rows}/>}</Resource>
}

export function History({ rows }) {
  const [limit, setLimit] = useState(15)
  const [status, filter] = useState('')
  const [part, select] = useState('')
  const visible = rows.filter(r => (!status || status === r.status) && (!part || part === r.component))
  return <section className="ev-box">
    <div className="ev-tools"><label>Component<select value={part} onChange={e => select(e.target.value)}>
      <option value="">All components</option>{[...new Set(rows.map(r => r.component))].map(c => <option key={c}>{c}</option>)}</select></label>
      <label>Resolution<select value={status} onChange={e => filter(e.target.value)}><option value="">All statuses</option>
        {['Unresolved', 'Partially resolved', 'Resolved and regression-tested', 'Not yet evaluated'].map(s => <option key={s}>{s}</option>)}</select></label>
      <span className="ev-pill">{visible.length} observations</span>
    </div>
    <p>Historical failures and evaluation gaps. A scenario can have several observations. Resolved cases passed offline regression checks. Live provider reliability remains unverified.</p>
    {visible.length ? <div className="ev-scroll"><table><thead><tr><th>Step · Scenario</th><th>Component</th><th>Issue</th><th>Expected</th><th>Observed</th><th>Resolution</th></tr></thead>
      <tbody>{visible.slice(0, limit).map((r, i) => <tr key={r.scenario + r.category + i}>
        <td><b>{r.scenario}</b></td><td>{r.component}</td><td>{r.category}</td><td>{pretty(r.expected)}</td><td>{pretty(r.actual)}</td>
        <td><details><summary className="ev-status">{r.status}</summary><p>Cause · {r.cause}</p><p>{r.limitation}</p></details></td>
      </tr>)}</tbody></table></div> : <p>No matching observations.</p>}
    {visible.length > limit && <button className="ev-btn" onClick={() => setLimit(limit + 15)}>Show more observations</button>}
  </section>
}
