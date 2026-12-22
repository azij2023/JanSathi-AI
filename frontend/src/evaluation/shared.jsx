import { formatMetric } from './data'
import { BookOpen, Info } from 'lucide-react'

export function Resource({ state: { data, error, retry }, children }) {
  if (error === 404) return <p className="ev-note" role="status">Evaluation unavailable. This development view requires local demo mode and an enabled evaluation API.</p>
  if (error) return <p className="ev-note" role="alert">Could not load evaluation data. <button className="ev-btn" onClick={retry}>Retry</button></p>
  if (data === undefined) return <p className="ev-note" role="status">Loading evaluation…</p>
  if (!data || data.length === 0) return <p className="ev-note">No records available.</p>
  return children(data)
}

export function EvidenceLink({ id, navigate, isolated }) {
  if (isolated) return <span className="ev-pill">Fixture · {id}</span>
  return <button className="ev-link" onClick={() => navigate('evidence', { source: id })}><BookOpen size={13}/>{id}</button>
}

export function Provenance({ metric: m }) {
  return <details className="ev-info">
    <summary><Info size={13}/>{m.dataset} · n={m.size}</summary>
    <p>{m.series} {m.definition}</p><p>{m.mode}{m.timestamp && ' · ' + m.timestamp}</p><p>{m.limitation}</p>
  </details>
}

export function Metrics({ rows }) {
  if (!rows.length) return <p>Not evaluated</p>
  return <div className="ev-scroll"><table><thead><tr><th>Measure</th><th>Value</th><th>Basis</th><th>Source &amp; scope</th></tr></thead>
    <tbody>{rows.map((m, i) => <tr key={i}><td>{m.series && m.series + ' · '}{m.name}</td><td><b>{formatMetric(m)}</b></td>
      <td>{m.denominator != null ? m.numerator + ' / ' + m.denominator : '—'}</td><td><Provenance metric={m}/></td></tr>)}</tbody></table></div>
}
