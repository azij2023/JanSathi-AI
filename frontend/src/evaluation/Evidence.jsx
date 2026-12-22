import { useResource, rawId } from './data'
import { useState } from 'react'
import { Network } from 'lucide-react'
import { Resource } from './shared'

export default function Evidence({ source, navigate }) {
  const state = useResource('evidence')
  return <Resource state={state}>{data => <Catalog rows={data} source={source} navigate={navigate}/>}</Resource>
}

export function Catalog({ rows, source = '', navigate }) {
  const [q, search] = useState('')
  const [id, select] = useState(source)
  const [service, filter] = useState('')
  const services = new Map(rows.flatMap(r => r.services.map(s => [s.id, s.label])))
  const visible = rows.filter(r => (!id || r.source_id === id) && (!service || r.services.some(s => s.id === service))
    && [r.original_text, r.section_title, r.section_id, r.document_title, r.source_id, ...r.linked.map(n => n.label)]
      .join(' ').toLowerCase().includes(q.trim().toLowerCase()))
  return <section>
    <div className="ev-box"><div className="ev-tools">
      <label>Search evidence<input type="search" placeholder="Passage, section or record" value={q} onChange={e => search(e.target.value)}/></label>
      <label>Source<select value={id} onChange={e => select(e.target.value)}><option value="">All sources</option>
        {rows.map(r => <option key={r.source_id}>{r.source_id}</option>)}</select></label>
      <label>Service<select value={service} onChange={e => filter(e.target.value)}><option value="">All pathways</option>
        {[...services].map(([key, title]) => <option key={key} value={key}>{title}</option>)}</select></label>
    </div><p>{visible.length} {visible.length === 1 ? 'source' : 'sources'} · Direct links show provenance. Factual entailment has not been evaluated.</p></div>
    {!visible.length && <p className="ev-note">No matching sources. Try clearing a filter.</p>}
    <div className="ev-grid">{visible.map(r => <article className="ev-box" key={r.source_id}>
      <span className="ev-kicker">{r.knowledge_mode} · {r.source_id} · v{r.document_version}</span>
      <h2>{r.section_title}</h2><p>{r.document_title} · p. {r.page_number} · § {r.section_id}</p>
      <details open><summary>Original passage</summary><blockquote>{r.original_text}</blockquote></details>
      <details><summary>Linked records ({r.linked.length})</summary>
        <p>{r.document_id}</p>{r.linked.map(n => <p key={n.id}><b>{n.kind}</b> · {n.label} ({rawId(n.id)})</p>)}</details>
      {!r.services.length && <p>No service pathway linked.</p>}
      {r.services.filter(s => !service || s.id === service).map(s => <button className="ev-link" key={s.id} onClick={() => navigate('graph', { service: rawId(s.id), node: 'source:' + r.source_id })}>
        <Network size={16}/>View graph · {s.label}</button>)}
    </article>)}</div>
  </section>
}
