import { useResource } from './data'
import { Resource } from './shared'

const groups = {
  all: 'Exact fact sets', held: 'Frozen subset', eight: 'Eight fields', corrections: 'Corrections',
  en: 'English', hi: 'Hindi', hinglish: 'Hinglish',
}
const ratio = pair => pair.join('/')

export default function CitizenAnalytics() {
  const state = useResource('parity')
  return <section className="ev-box ev-citizen">
    <h2>Citizen preparation · 19.7E</h2>
    <Resource state={state}>{({ baseline, results, journeys, browser, startup_ms, warm_ms }) => {
      const columns = [baseline.citizen, results.citizen, results.demo]
      const citizen = results.citizen
      return <>
        <p>Same structured information in {ratio(results.paired)} pairs, up from {ratio(baseline.paired)}.
          Only the isolated demo can assess fictional services. Citizen reports leave readiness unassessed.</p>
        <div className="ev-scroll"><table>
          <thead><tr><th>Paired text scenarios</th><th>Citizen before</th><th>Citizen now</th><th>Demo now</th></tr></thead>
          <tbody>{Object.entries(groups).map(([key, label]) => <tr key={key}>
            <th scope="row">{label}</th>{columns.map((r, i) => <td key={i}>{ratio(r.groups[key])}</td>)}
          </tr>)}
          {Object.entries({ f1: 'Entity F1', report_match: 'State projected into report / 120',
            conflict_match: 'Expected conflicts / 120', repeat: 'Identical repeated questions',
            first_ms: 'First turn (ms)', median_ms: 'Median turn (ms)', p95_ms: 'p95 (ms)' })
            .map(([key, label]) => <tr key={key}>
              <th scope="row">{label}</th>{columns.map((r, i) => <td key={i}>{Number(r[key].toFixed(4))}</td>)}
            </tr>)}</tbody>
        </table></div>
        <p>Isolated cold server startup took {startup_ms} ms. Repeating the citizen paragraph on a warm workflow
          took {warm_ms.toFixed(2)} ms at the median, excluding browser and network time.</p>
        <h3>Citizen recovery and isolation</h3>
        <p>{ratio(journeys.passed)} API journeys passed, {ratio(journeys.isolated)} blocked another owner and
          {' '}{ratio(journeys.source)} used local routes. Service data appeared in {citizen.service_data}/120 citizen cases.</p>
        <h3>Reported paragraph · English report and PDF</h3>
        <div className="ev-scroll"><table><thead><tr><th>Browser</th><th>Report</th><th>PDF</th><th>First reply</th><th>PDF time</th></tr></thead>
          <tbody>{browser.map((r,i) => <tr key={i}><th scope="row">{['Chrome before', 'Chrome', 'Edge'][i]}</th>
            <td>{r.fields}/8</td><td>{r.printed}/8</td><td>{r.turns_ms[0]} ms</td><td>{r.pdf_ms} ms</td></tr>)}</tbody>
        </table></div>
        <p>Scripted conversations, including typed speech transcripts. {citizen.groups.held[1] - citizen.groups.held[0]} frozen cases
          missed their target. A number given without an income question can stay unresolved. First turns exclude server startup.</p>
      </>
    }}</Resource>
  </section>
}
