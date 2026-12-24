import { useResource, formatMetric } from '../evaluation/data'
import { lazy, Suspense, useState } from 'react'
import { LayoutDashboard, Network, Route, BookOpen, ChartColumn, CircleAlert, FlaskConical,
  Layers, ShieldCheck, Waypoints, ListChecks, Languages, Timer, Search, Split } from 'lucide-react'
import { Resource, Provenance } from '../evaluation/shared'
import '../evaluation/dashboard.css'

const tabs = [
  ['overview', 'Overview', LayoutDashboard, Overview],
  ['graph', 'Knowledge Graph', Network, lazy(() => import('../evaluation/Graph'))],
  ['trace', 'Reasoning Trace', Route, lazy(() => import('../evaluation/Trace'))],
  ['evidence', 'Evidence Explorer', BookOpen, lazy(() => import('../evaluation/Evidence'))],
  ['benchmarks', 'Benchmark Analytics', ChartColumn, lazy(() => import('../evaluation/Analytics'))],
  ['failures', 'Failure Analysis', CircleAlert, lazy(() => import('../evaluation/Failures'))],
]
const icons = { Knowledge: [Layers, Waypoints, ShieldCheck, ListChecks], Understanding: [Languages],
  Retrieval: [Search], Assessments: [ListChecks], 'Turn latency': [Timer], Routing: [Split] }

function PublicScholarship() {
  const state = useResource('public-scholarship')
  return <Resource state={state}>{result => <section className="ev-box">
    <h2>Public scholarship preparation</h2>
    <h3>Step 19.8 · Public reliability</h3>
    <p>32 of 51 journeys passed every turn, up from 24. Final answers alone passed in 35.
      Marks corrections and Hindi requests for alternatives still need work.</p>
    <p>Both versions passed 90 of 90 held cases across three template families.
      Same-author synthetic evaluation · zero independent reviews · separate from the 40 known regressions.</p>
    <p>Organizer readiness remains blocked without an approved pack.
      See docs/step19-8 for the frozen scoring rules and failures.</p>
    <p>Catalog {result.catalog} · {result.academic_year} · current application status unverified</p>
    <p>One reviewed public scheme. Zero organizer-approved packs in the checkout.</p>
    <h3>Pre-implementation follow-up prompts</h3>
    <ul>{Object.entries(result.frozen_intents).map(([language, score]) =>
      <li key={language}>{language} {score.passed.join(' / ')}</li>)}</ul>
    <p>Numeric boundary combinations {result.numeric_comparison.join(' / ')}</p>
    <h3>Step 19.7F.2 · Context and document safety</h3>
    <p>24 December 2026 · Public mode · synthetic text, no independent review</p>
    <p>Development 116/120 initially, 120/120 on replay. Frozen prompts 60/60 on first run.
      Journey endpoints 38/40 initially, 40/40 on replay.</p>
    <p>Observed on replay across 180 prompts · 0/15 future expiry reversals,
      0/33 student comparison transfers and 12/12 authority refusals.
      These checks cover selected outcomes only.</p>
    <h3>Step 19.7F · Historical results</h3>
    <p>Synthetic workflow replays {result.journeys.passed.join(' / ')} across {result.journeys.turns} turns</p>
    <p>First turn {result.journeys.first_ms} ms · warm median {result.journeys.warm_median_ms} ms</p>
    <p>Live Groq requests {result.live_groq_requests}</p>
  </section>}</Resource>
}

export function Overview({ rows }) {
  return <div className="ev-overview">
    {[...new Set(rows.map(r => r.group))].map(group => <section key={group}>
      <h2>{group === 'Retrieval' ? 'Hybrid retrieval' : group}
        {group === 'Routing' && <span className="ev-pill">Historical provider run</span>}</h2>
      <div className="ev-cards">{rows.filter(r => r.group === group).map((m, i) => {
        const Icon = icons[group]?.[i] || icons[group]?.[0] || CircleAlert
        return <article className="ev-box" key={m.name}>
          <div className="ev-row"><Icon size={17}/>{m.name}</div>
          <strong>{formatMetric(m)}</strong>{m.denominator != null && <small>{m.numerator} / {m.denominator}</small>}
          <Provenance metric={m}/>
        </article>
      })}</div>
    </section>)}
    <p>Open any source label for the method and limitations. Each benchmark measures a different task.</p>
    <PublicScholarship />
  </div>
}

export function Dashboard({ rows }) {
  const [{ tab, params }, setPage] = useState({ tab: 'overview', params: {} })
  const navigate = (tab, params = {}) => {
    setPage({ tab, params })
    document.getElementById('ev-' + tab)?.focus()
  }
  const Panel = tabs.find(t => t[0] === tab)[3]
  return <>
    <div role="tablist" aria-label="Evaluation views" className="ev-tabs" onKeyDown={event => {
      const i = tabs.findIndex(t => t[0] === tab)
      const next = { ArrowLeft: i-1, ArrowRight: i+1, Home: 0, End: tabs.length-1 }[event.key]
      if (next !== undefined) {
        event.preventDefault()
        navigate(tabs[(next + tabs.length) % tabs.length][0])
      }
    }}>
      {tabs.map(([key, label, Icon]) => <button role="tab" key={key} id={'ev-' + key} aria-controls="ev-content"
        aria-selected={tab === key} tabIndex={tab === key ? 0 : -1} onClick={() => navigate(key)}><Icon size={16}/>{label}</button>)}
    </div>
    <div id="ev-content" role="tabpanel" aria-labelledby={'ev-' + tab} tabIndex={0}>
      <Suspense fallback={<p role="status">Loading view…</p>}><Panel rows={rows} navigate={navigate} {...params}/></Suspense>
    </div>
  </>
}

export default function EvaluationPage() {
  const state = useResource('overview')
  return <div className="page-wrap ev" lang="en">
    <header className="ev-header"><div><span className="eyebrow"><span className="eyebrow-line"/>DEVELOPMENT ONLY</span>
      <h1>Evaluation dashboard</h1></div>
      <div className="ev-warning"><FlaskConical size={19}/><div><b>Fictional demonstration</b><br/>Synthetic cases · Licensed speech metrics · No official decisions</div></div>
    </header>
    <Resource state={state}>{rows => <Dashboard rows={rows}/>}</Resource>
  </div>
}
