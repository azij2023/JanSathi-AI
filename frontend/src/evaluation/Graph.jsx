import { useResource, rawId, layout } from './data'
import { useState } from 'react'
import { ReactFlow, Background, Controls, MiniMap, Position, Handle } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { Landmark, ListChecks, Scale, FileText, ShieldAlert, Signpost, BookOpen, RotateCcw, Route } from 'lucide-react'
import { Resource, EvidenceLink } from './shared'

const types = {
  service: [Landmark, '#163958'], requirement: [ListChecks, '#00776b'], rule: [Scale, '#6242a0'],
  document: [FileText, '#1d61ae'], exception: [ShieldAlert, '#9c4c12'], action: [Signpost, '#9e3264'], source: [BookOpen, '#396b18'],
}

function Card({ data }) {
  const [Icon, color] = types[data.kind]
  return <div className={'ev-node' + (data.focus ? ' focus' : '')} style={{ '--kind': color }}>
    <Handle position={Position.Left} type="target"/>
    <small><Icon size={15}/>{data.kind}</small><b>{data.label}</b>
    <Handle position={Position.Right} type="source"/>
  </div>
}
const nodeTypes = { record: Card }

export default function Graph({ navigate, service = '', node }) {
  const [{ active, initial }, setActive] = useState({ active: service, initial: node })
  const state = useResource('graph' + (active ? '?service=' + active : ''))
  return <Resource state={state}>{graph => <Explorer key={active} graph={graph} initial={initial}
    navigate={navigate} change={next => setActive({ active: next })}/>}</Resource>
}

function Explorer({ graph, navigate, initial, change }) {
  const [focus, setFocus] = useState(initial || graph.service)
  const [filter, setFilter] = useState(initial ? 'all' : 'requirement')
  const [query, setQuery] = useState('')
  const [path, setPath] = useState(null)
  const [revision, setRevision] = useState(0)
  const detail = useResource('graph/nodes/' + focus + '?service=' + rawId(graph.service))
  const { nodes, edges } = layout(graph, focus, filter, path)
  const search = graph.nodes.filter(n => (n.label + ' ' + n.id).toLowerCase().includes(query.trim().toLowerCase()))
  const neighbors = graph.edges.filter(e => e.source === focus || e.target === focus)
  const select = (id, type = 'all') => {
    setFocus(id)
    setFilter(type)
    setQuery('')
    setPath(null)
    setRevision(i => i + 1)
  }
  return <section className="ev-box">
    <div className="ev-tools">
      <label>Service pathway<select value={graph.service} onChange={e => change(rawId(e.target.value))}>
        {graph.services.map(s => <option value={s.id} key={s.id}>{s.label}</option>)}</select></label>
      <label>Find a node<input type="search" value={query} placeholder="Search names or IDs" onChange={e => setQuery(e.target.value)}/></label>
      <button className="ev-btn" onClick={() => select(graph.service, 'requirement')}><RotateCcw size={14}/>Reset view</button>
      <button className="ev-btn" onClick={() => select(focus, filter === 'all' && !path ? 'none' : 'all')}>
        {filter === 'all' && !path ? 'Collapse' : 'Expand'} relationships</button>
    </div>
    {query && <div className="ev-row ev-note">{search.length ? search.map(n =>
      <button key={n.id} className="ev-link" onClick={() => select(n.id)}>{n.label}</button>) : 'No matching nodes'}</div>}
    <div className="ev-row ev-legend">Show neighbors
      {Object.entries(types).map(([key, [Icon, color]]) => <button key={key} style={{ color }}
        aria-pressed={!path && filter === key} onClick={() => select(focus, key)}><Icon size={14}/>{key}</button>)}
    </div>
    <div className="ev-split">
      <div className="ev-plot">
        <ReactFlow key={revision + ':' + filter + ':' + edges.map(e => e.id).join()} defaultNodes={nodes} defaultEdges={edges}
          nodeTypes={nodeTypes} onNodeClick={(_, n) => select(n.id)} nodesConnectable={false} nodesDraggable={false}
          minZoom={0.1} fitView fitViewOptions={{ padding: 0.32, maxZoom: 0.96 }}>
          <Background gap={20}/><Controls showInteractive={false}/>
          <MiniMap nodeColor={n => types[n.data.kind][1]} style={{ width: 116, height: 76 }}/>
        </ReactFlow>
      </div>
      <aside className="ev-detail">
        <Resource state={detail}>{d => <>
          <span className="ev-kicker">{d.kind} · {graph.nodes.length} nodes in pathway</span>
          <h2>{d.label}</h2><code>{d.id}</code><p>{d.description}</p>
          {!!d.paths.length && <button className="ev-btn primary" onClick={() => setPath(d.paths[0])}><Route size={15}/>Trace supporting evidence</button>}
          {path && <div className="ev-note">{d.paths.length > 1 && <select aria-label="Evidence path" value={d.paths.indexOf(path)}
            onChange={e => setPath(d.paths[Number(e.target.value)])}>{d.paths.map((p, i) =>
              <option value={i} key={i}>{i + 1} · {rawId(p.at(-1).target)}</option>)}</select>}
            {path.map(e => <p key={e.source}>{rawId(e.source)} → {e.relationship}</p>)}
            <EvidenceLink navigate={navigate} id={rawId(path.at(-1).target)}/></div>}
          <h3>Direct sources</h3>
          {d.references.map(r => <div key={r.source_id}><EvidenceLink navigate={navigate} id={r.source_id}/> p. {r.page_number} · {r.section_title}<p>{r.document_title}</p></div>)}
          {!d.references.length && 'No direct source'}
        </>}</Resource>
        <h3>Connected records · {neighbors.length}</h3>
        {neighbors.map(e => {
          const id = e.source === focus ? e.target : e.source
          return <button key={e.relationship + id} className="ev-related" onClick={() => select(id)}>
            <small>{e.source === focus ? '→' : '←'} {e.relationship}</small>{graph.nodes.find(n => n.id === id).label}</button>
        })}
      </aside>
    </div>
    <p>{path ? 'Highlighted citation path' : edges.length ? 'Select a node to focus its connections.' : 'No visible neighbors. Expand relationships or choose another type.'} Use the connected records list for keyboard navigation.</p>
  </section>
}
