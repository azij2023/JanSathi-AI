import { useState } from 'react'
import { useResource, pretty } from './data'
import { Resource } from './shared'

const names = {
  complete: 'All checks passed', journey: 'Multi-turn success', entities: 'Exact fact set',
  education_level: 'Current class', previous_exam_level: 'Exam class', multi_fact: 'Three or more facts',
  negation: 'Missing income proof', redundant: 'Unnecessary final question ↓',
  repeats: 'Repeated question ↓', claims: 'Unsupported claim ↓', false_conflict: 'False conflict ↓',
}

function score(pair) {
  if (!pair?.[1]) return '—'
  const [n, total] = pair
  return n + '/' + total + ' · ' + (n * 100 / total).toFixed(1) + '%'
}

export default function ContextAnalytics() {
  const state = useResource('context')
  const [group, choose] = useState('all')
  return <section className="ev-box ev-context">
    <div className="ev-tools">
      <h2>Conversation context · 19.7C</h2>
      <label>Replay set<select value={group} onChange={e => choose(e.target.value)}>
        {Object.entries({ all: 'All cases', d: 'Development', f: 'Held out', en: 'English', hi: 'Hindi', hinglish: 'Roman Hindi & Hinglish' })
          .map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
    </div>
    <Resource state={state}>{({ before, results: initial, revised: results }) => <>
      <p>Offline scripted conversations. Lower is better for rows marked ↓. A repeated question can be a necessary confirmation.</p>
      <div className="ev-scroll"><table>
        <thead><tr><th>Measure</th><th>Before</th><th>First run</th><th>Revised</th></tr></thead>
        <tbody>{Object.entries(results.groups[group]).map(([key, pair]) =>
          <tr key={key}><th scope="row">{names[key] || pretty(key)}</th>
            <td>{score(before.groups[group][key])}</td><td>{score(initial.groups[group][key])}</td><td>{score(pair)}</td></tr>)}</tbody>
      </table></div>
      <h3>All turns · first request / warm median / warm p95</h3>
      {[before, results].map((run, i) => <p key={i}>{i ? 'Updated' : 'Before'} · {[run.cold_ms, run.warm_ms, run.p95_ms].map(n => n.toFixed(1)).join(' / ')} ms</p>)}
      <details><summary>Remaining failures across all sets ({results.failures.length})</summary>
        <p>{results.failures.join(', ') || 'None'}</p>
        <p>See the per-turn traces in evaluation/step19_7c_revised_trace.jsonl for each case ID.</p>
      </details>
    </>}</Resource>
  </section>
}
