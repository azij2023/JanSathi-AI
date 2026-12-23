import { useResource, pretty } from './data'
import { useState } from 'react'
import { CheckCircle2, MinusCircle, CircleAlert } from 'lucide-react'
import { Resource, EvidenceLink } from './shared'
import { formatIndicator } from '../dev/preview'

export default function Trace({ navigate }) {
  const state = useResource('scenarios')
  return <Resource state={state}>{data => <Scenarios rows={data} navigate={navigate}/>}</Resource>
}

function Scenarios({ rows, navigate }) {
  const [id, select] = useState(rows[0].id)
  const [turn, setTurn] = useState(0)
  const state = useResource('scenarios/' + id)
  return <>
    <div className="ev-tools ev-box"><label>Recorded offline scenario<select value={id} onChange={e => { select(e.target.value); setTurn(0) }}>
      {rows.map(r => <option key={r.id} value={r.id}>{r.title}</option>)}</select></label>
      {state.data?.turns.length > 1 && <label>Conversation turn<select value={turn} onChange={e => setTurn(Number(e.target.value))}>
        {state.data.turns.map((_, i) => <option key={i} value={i}>Turn {i + 1}</option>)}</select></label>}
      <span className="ev-pill">Seeded synthetic state · Provider disabled</span>
    </div>
    <Resource state={state}>{r => <Playback key={id + turn} recording={r} turn={r.turns[turn]} navigate={navigate}/>}</Resource>
  </>
}

export function Playback({ recording, turn, navigate }) {
  const previous = recording.turns[recording.turns.indexOf(turn) - 1]
  const changes = turn.stages.filter(stage => stage.status !== 'skipped' && stage.outputs &&
    Object.keys(stage.outputs).length && JSON.stringify(stage.outputs) !==
      JSON.stringify(previous?.stages.find(item => item.node === stage.node)?.outputs))
  const isolated = recording.fixture !== 'canonical'
  const links = ids => <div className="ev-row">{ids.map(id => <EvidenceLink key={id} id={id} navigate={navigate} isolated={isolated}/>)}</div>
  return <>
    {isolated && <p className="ev-warning">Isolated waiver fixture · Modified sources are excluded from the canonical explorer.</p>}
    <div className="ev-grid">
      <section className="ev-box">
        <span className="ev-kicker">Citizen input · {turn.language} · {turn.ms} ms</span>
        <blockquote>{turn.message}</blockquote>
        <h2>{previous ? 'Stage outputs changed since last turn' : 'Recorded stage outputs'}</h2>
        <p>{changes.map(stage => stage.title).join(' · ') || 'No changes recorded'}</p>
        <h2>Execution order</h2>
        {turn.stages.map((s, i) => <details className="ev-stage" key={s.node}>
          <summary>{s.status === 'skipped' ? <MinusCircle size={16}/> : ['failed', 'unavailable'].includes(s.status) ? <CircleAlert size={16}/> : <CheckCircle2 size={16}/>}
            {s.status !== 'skipped' && (i + 1) + '. '}{s.title}<small>{s.status} {s.ms != null && s.ms + ' ms'}</small></summary>
          <p>{s.explanation}</p>{s.status !== 'skipped' && <>
            <h3>Input</h3><pre>{JSON.stringify(s.inputs, null, 2)}</pre>
            <h3>Observed output</h3><pre>{JSON.stringify(s.outputs, null, 2)}</pre>{links(s.sources)}</>}
        </details>)}
        <p>Recorded {recording.recorded} · Pack v{recording.version}</p>
      </section>
      <section className="ev-box">
        <span className="ev-kicker">Self-reported document readiness</span>
        <h2>{formatIndicator(turn.readiness, { notAssessed: 'Not assessed', na: 'Not applicable', provisional: 'Provisional', open: 'unresolved' })}</h2>
        <p>Next action · {pretty(turn.action)}</p>
        <h2>Requirement decisions</h2>
        {!turn.decisions.length && <p>No policy evaluation on this route.</p>}
        {turn.decisions.map(r => <div className="ev-rule" key={r.requirement}>
          <div className="ev-row justify-between"><b>{r.name}</b><span className="ev-pill" data-outcome={r.outcome}>{r.explanation}</span></div>
          <p>Reported · {r.value == null ? 'Unknown' : String(r.value)}</p>
          {r.reason !== r.outcome && <p>Reason · {pretty(r.reason)}</p>}
          {!r.rules.length && r.reason === r.outcome && <p>No comparison executed.</p>}
          {r.rules.map(rule => <p key={rule.rule_id}><code>{rule.rule_id}</code> · {rule.normalized_value ?? 'Unknown'} {rule.operator} {JSON.stringify(rule.expected_value)} {pretty(rule.unit)} → {rule.truth} {rule.reasons.map(pretty).join(', ')}</p>)}
          <small>Exceptions · {r.exceptions.join(', ') || 'None applied'} · Missing · {r.missing.map(pretty).join(', ') || 'None'}</small>
          {links(r.sources)}
        </div>)}
      </section>
    </div>
    <div className="ev-box mt-4"><h2>Final response</h2><p>{turn.response}</p></div>
  </>
}
