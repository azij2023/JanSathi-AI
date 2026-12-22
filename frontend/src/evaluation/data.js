import { useEffect, useState } from 'react'
import { apiClient } from '../services/api'

export function useResource(path) {
  const [request, setRequest] = useState({})
  const [attempt, retry] = useState(0)
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const update = state => {
      if (!controller.signal.aborted) setRequest({ path, attempt, ...state })
    }
    // Skip a development StrictMode effect that was immediately disposed.
    queueMicrotask(() => {
      if (controller.signal.aborted) return
      apiClient.get('/api/v1/evaluation/' + path, { signal: controller.signal, withCredentials: false })
        .then(({ data }) => update({ data }))
        .catch(error => update({ error: error.status || 'network' }))
    })
    return () => controller.abort()
  }, [path, attempt])
  return request.path === path && request.attempt === attempt
    ? { ...request, retry: () => retry(n => n + 1) } : {}
}

export const rawId = id => id.split(':')[1]
export const pretty = s => s?.replaceAll('_', ' ')
export function formatMetric(m) {
  if (!Number.isFinite(m.value)) return 'Unavailable'
  const digits = m.unit === 'ratio' ? 4 : m.unit === 'ms' ? 3 : 2
  return Number(m.value.toFixed(digits)).toLocaleString('en', { maximumFractionDigits: digits }) +
    ({ '%': '%', ms: ' ms' }[m.unit] || '')
}

export function layout(graph, focus, filter, path) {
  const rows = new Map(graph.nodes.map(n => [n.id, n]))
  const links = path || graph.edges.filter(e => {
    if (e.source !== focus && e.target !== focus) return false
    const neighbor = e.source === focus ? e.target : e.source
    return filter === 'all' || rows.get(neighbor).kind === filter
  })
  const columns = path ? [[path[0].source], ...links.map(e => [e.target])] :
    [links.filter(e => e.target === focus).map(e => e.source), [focus], links.filter(e => e.source === focus).map(e => e.target)]
  const nodes = columns.flatMap((ids, col) => [...new Set(ids)].map((id, index) => ({
    id, type: 'record', initialWidth: 214, initialHeight: 92, ariaLabel: rows.get(id).label, data: { ...rows.get(id), focus: id === focus },
    position: { x: col * 400, y: 128 * (index - (ids.length - 1) / 2) },
  })))
  const color = path ? '#00776b' : '#607b94'
  const edges = links.map(({ source, target, relationship }) => ({
    source, target, id: source + relationship + target, type: 'straight', label: relationship,
    style: { stroke: color, strokeWidth: path ? 3 : 1.6 }, labelStyle: { fill: color, fontSize: 11, fontWeight: 700 },
    markerEnd: { type: 'arrowclosed', color },
  }))
  return { nodes, edges }
}

export function comparison(rows) {
  return [...new Set(rows.map(r => r.series))].map(name => ({
    name, ...Object.fromEntries(rows.filter(r => r.series === name).map(r => [r.name, r.value])),
  }))
}
