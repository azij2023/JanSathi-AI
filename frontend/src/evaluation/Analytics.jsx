import CitizenAnalytics from './CitizenAnalytics'
import { useResource, comparison } from './data'
import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import RecoveryAnalytics from './RecoveryAnalytics'
import ContextAnalytics from './ContextAnalytics'
import SpeechAnalytics from './SpeechAnalytics'
import { Resource, Metrics } from './shared'

export default function Analytics() {
  const state = useResource('benchmarks')
  return <Resource state={state}>{rows => <Analysis rows={rows}/>}</Resource>
}

function Chart({ data, keys, unit }) {
  if (!data.length) return null
  return <div className="ev-chart" aria-hidden="true">
    <ResponsiveContainer width="100%" height="100%" minWidth={0}>
      <BarChart data={data} layout="vertical" margin={{ right: 30 }}>
        <CartesianGrid horizontal={false} stroke="#e3eaf0"/>
        <XAxis type="number" unit={unit} domain={[0, unit === '%' ? 100 : 'auto']} tickCount={5}/>
        <YAxis type="category" dataKey="name" width={106} tick={{ fill: '#344f68' }}/>
        <Tooltip formatter={v => Number(v.toFixed(3)) + unit} cursor={{ fill: '#eef6f7' }}/>
        {keys.length > 1 && <Legend/>}
        {keys.map((key, i) => <Bar dataKey={key} key={key} fill={['#173d60', '#098578', '#7e60b5'][i]}
          isAnimationActive={false} radius={[0, 4, 4, 0]} maxBarSize={24}/>)}
      </BarChart>
    </ResponsiveContainer>
  </div>
}

export function Analysis({ rows }) {
  const [split, setSplit] = useState('overall')
  const [latency, setLatency] = useState(false)
  const group = name => rows.filter(r => r.group === name)
  const retrieval = group('Retrieval').filter(r => r.mode.endsWith(split))
  const languages = group('Language')
  const single = (name, label) => group(name).map(r => ({ name: r.name, [label]: r.value }))
  return <>
    <SpeechAnalytics />
    <CitizenAnalytics />
    <RecoveryAnalytics />
    <ContextAnalytics />
    <div className="ev-tools ev-box"><label>Retrieval split<select value={split} onChange={e => setSplit(e.target.value)}>
      <option value="overall">All cases</option><option value="development">Development</option><option value="held out">Held out</option>
    </select></label>
      <button className="ev-btn" onClick={() => setLatency(!latency)}>Show {latency ? 'hit rates' : 'latency'}</button>
      <span>Same queries and expected sources within each split</span></div>
    <div className="ev-grid">
      <section className="ev-box"><h2>Retrieval · {latency ? 'query time' : 'source matches'}</h2>
        <Chart data={comparison(retrieval)} keys={latency ? ['Mean', 'Median', 'P95'] : ['Hit rate @1', 'Hit rate @3']} unit={latency ? ' ms' : '%'}/>
        <details><summary>Ranks, MRR, timings &amp; sources</summary><Metrics rows={retrieval}/></details>
      </section>
      <section className="ev-box"><h2>Intent by language</h2>
        <Chart data={comparison(languages)} keys={['Intent accuracy']} unit="%"/><Metrics rows={languages}/>
      </section>
      <section className="ev-box"><h2>Policy outcomes</h2><Metrics rows={group('Policy')}/></section>
      <section className="ev-box"><h2>Document intelligence</h2><Metrics rows={group('Documents')}/></section>
      <section className="ev-box"><h2>Workflow latency</h2><p>Historical offline turns include startup. A slow first load can skew the average.</p>
        <Chart data={single('Turn latency', 'Time')} keys={['Time']} unit=" ms"/><Metrics rows={group('Turn latency')}/></section>
      <section className="ev-box"><h2>Historical routing</h2><p>Step 7.4 hybrid cases only. No live requests from this dashboard.</p>
        <Chart data={single('Routing', 'Share')} keys={['Share']} unit="%"/><Metrics rows={group('Routing')}/></section>
    </div>
    <section className="ev-box mt-4"><h2>Extraction · rerun and original</h2>
      <p>The same cases were evaluated twice. Expand the source for the run details.</p>
      <details><summary>Compare extraction runs</summary><Metrics rows={[...group('Understanding'), ...group('Archive')]}/></details></section>
    <section className="ev-box mt-4"><h2>Step 7.3 · legacy extraction</h2>
      <p>These earlier splits use different expected fields. Unknown intents count as misses before provider fallback.</p>
      <details open><summary>Development and held-out results</summary><Metrics rows={group('Legacy')}/></details></section>
    <section className="ev-box mt-4"><h2>Performance &amp; usage</h2><Metrics rows={group('Performance')}/></section>
    {!!group('Unavailable').length && <Metrics rows={group('Unavailable')}/>}
  </>
}
