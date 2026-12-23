import { useResource } from './data'
import { Resource } from './shared'

const percent = value => (100 * value).toFixed(1) + '%'
const groups = { all: 'All short replies', hinglish: 'Hinglish', f: 'Held out', s: 'Enrollment', d: 'Document replies' }

export default function RecoveryAnalytics() {
  const state = useResource('recovery')
  return <section className="ev-box ev-recovery">
    <h2>Short answers and recovery · 19.7D</h2>
    <Resource state={state}>{({ before, results, journeys, audio }) => <>
      <h3>Contextual interpretation · scripted text</h3>
      <div className="ev-scroll"><table>
        <thead><tr><th>Measure</th><th>Before</th><th>After</th></tr></thead>
        <tbody>{Object.entries(groups).map(([key, title]) => <tr key={key}>
          <th scope="row">{title}</th><td>{before.scores[key].join('/')}</td><td>{results.scores[key].join('/')}</td>
        </tr>)}
        {Object.entries({ false_positive: 'Incorrect positives', clarification: 'Clarifications', repeat: 'Same question again' })
          .map(([key, title]) => <tr key={key}><th scope="row">{title} / 150</th>
            <td>{before[key]}</td><td>{results[key]}</td></tr>)}</tbody>
      </table></div>
      <h3>Voice only · synthetic single answers</h3>
      <p>Raw and normalized word error rates penalize script changes. Correct counts require the expected meaning.
        Retry shows additional correct answers on unresolved clean clips, simulated offline.</p>
      <div className="ev-scroll"><table>
        <thead><tr>{['Decoder / mode / condition', 'Raw WER', 'Normalized WER', 'Correct', 'Incorrect positives',
          'Retry', 'Median ms', 'p95 ms', 'Peak MiB'].map(title => <th key={title}>{title}</th>)}</tr></thead>
        <tbody>{Object.entries(audio).map(([key, r]) => <tr key={key}>
          <th scope="row">{key}</th><td>{percent(r.wer)}</td><td>{percent(r.normalized)}</td>
          <td>{r.hits}/{r.n}</td><td>{r.false_positive}</td>
          <td>{key.endsWith('/clean') && r.n === 20 && !key.startsWith('indic_multi') ? r.recovered + '/' + r.retry_candidates : '—'}</td>
          <td>{r.median}</td><td>{r.p95}</td><td>{r.peak}</td>
        </tr>)}</tbody>
      </table></div>
      <h3>Assisted recovery · scripted conversations</h3>
      <p>On the 20 clean IndicConformer RNN-T clips, a scripted user selecting the intended answer recovered
        {' '}{audio['indic_multi_rnnt/hi/clean'].button_recoveries} more replies after voice recognition.
        The partial Small Hindi run stopped early due to latency.</p>
      <p>{journeys.buttons.join('/')} with buttons and {journeys.all.join('/')} across all scripted journeys reached the expected state.
        The browser demonstration uses manual transcript review. No human editing rate was measured.</p>
      <p>{results.scores.f[1] - results.scores.f[0]} held-out replies missed their target. Review names, amounts and negatives before sending.</p>
    </>}</Resource>
  </section>
}
