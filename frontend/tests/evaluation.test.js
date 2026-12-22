import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test, after } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

const vite = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
after(() => vite.close())
globalThis.window = { location: new URL('http://localhost:5173/') }
const load = name => vite.ssrLoadModule('/src/evaluation/' + name)
const { Dashboard } = await vite.ssrLoadModule('/src/pages/EvaluationPage.jsx')
const { Resource, EvidenceLink } = await load('shared.jsx')
const { Catalog } = await load('Evidence.jsx')
const { Playback } = await load('Trace.jsx')
const { History } = await load('Failures.jsx')
const { formatMetric, layout, comparison } = await load('data.js')
const render = (component, props) => renderToStaticMarkup(createElement(component, props))
const recordings = JSON.parse(readFileSync(new URL('../../evaluation/step18_traces.json', import.meta.url)))
const sample = { name: 'Sample', group: 'Knowledge', unit: '%', value: 25.1245,
  size: 4, numerator: 1, denominator: 4, dataset: 'Synthetic cases', limitation: 'Fixture only', mode: 'Offline' }

test('overview renders all six tabs and expandable provenance', () => {
  const html = render(Dashboard, { rows: [sample] })
  assert.equal(html.match(/role="tab"/g).length, 6)
  for (const text of ['25.12%', '1 / 4', 'Synthetic cases', 'Offline', 'Fixture only', 'aria-selected="true"']) {
    assert.ok(html.includes(text))
  }
})

test('resource loading, error, disabled and empty responses never render stale results', () => {
  for (const [state, pattern] of [[{}, /Loading/], [{ error: 503 }, /Retry/], [{ error: 404 }, /unavailable/],
    [{ data: [] }, /No records/], [{ data: null }, /No records/]]) {
    assert.match(render(Resource, { state, children: () => assert.fail() }), pattern)
  }
})

test('format preserves missing, zero and reciprocal ranks', () => {
  assert.equal(formatMetric({ value: null }), 'Unavailable')
  assert.equal(formatMetric({ value: 0, unit: '%' }), '0%')
  assert.equal(formatMetric({ value: 0.985294, unit: 'ratio' }), '0.9853')
  assert.equal(formatMetric({ value: 0.025, unit: 'ms' }), '0.025 ms')
})

test('focus, expand, type filter and path use directed edges with distinct positions', () => {
  const nodes = ['service', 'requirement', 'rule', 'source', 'document'].map(kind => ({ kind, id: kind }))
  const edges = [['service','requirement'], ['requirement','rule'], ['rule','source'], ['requirement','document']]
    .map(([source, target]) => ({ source, target, relationship: source + target }))
  const g = { nodes, edges }
  const focus = layout(g, 'requirement', 'all')
  assert.equal(focus.nodes.filter(n => n.data.focus).length, 1)
  assert.equal(focus.edges.length, 3)
  assert.equal(layout(g, 'requirement', 'rule').edges[0].target, 'rule')
  assert.equal(layout(g, 'rule', 'none').nodes.length, 1)
  const path = layout(g, 'requirement', '', edges.slice(0,3))
  assert.deepEqual(path.nodes.map(n => n.id), ['service', 'requirement', 'rule', 'source'])
  assert.equal(new Set(path.nodes.map(n => n.position.x)).size, 4)
  assert.deepEqual(path.edges.map(e => e.label), edges.slice(0,3).map(e => e.relationship))
})

test('trace shows the selected turn and waiver cannot navigate to canonical evidence', () => {
  const show = (key, i = 0) => {
    const recording = recordings.find(r => r.id === key)
    return render(Playback, { recording, turn: recording.turns[i] })
  }
  assert.match(show('correction', 1), /does not appear satisfied/)
  assert.match(show('income'), /Provisional/)
  assert.match(show('authority'), /No policy evaluation/)
  assert.match(show('complete'), /src-rule-a/)
  assert.doesNotMatch(show('exemption'), /ev-link/)
  assert.match(show('exemption'), /Isolated waiver/)
  assert.match(render(EvidenceLink, { id: 'src-facts' }), /button/)
})

test('evidence navigation filters source text safely and offers graph links', () => {
  const rows = ['first', 'second'].map(source_id => ({ source_id, linked: [], services: [{ id: 'service:x', label: 'Example' }],
    original_text: '<script>' + source_id + '</script>' }))
  const html = render(Catalog, { source: 'second', rows })
  assert.match(html, /View graph/)
  assert.match(html, /&lt;script&gt;second/)
  assert.doesNotMatch(html, /<script>|&lt;script&gt;first/)
  assert.match(render(Catalog, { source: 'absent', rows }), /No matching sources/)
})

test('chart series use the measured values without filling missing bars', () => {
  const result = comparison([{ series: 'A', name: 'Mean', value: 9 }, { series: 'B', name: 'P95', value: 12 }])
  assert.deepEqual(result, [{ name: 'A', Mean: 9 }, { name: 'B', P95: 12 }])
})

test('failure view retains status, actual and limitation', () => {
  const html = render(History, { rows: [{ component: 'Speech', scenario: 'Audio', actual: 'Unavailable',
    status: 'Not yet evaluated', limitation: 'Missing labels' }] })
  assert.match(html, /Not yet evaluated/)
  assert.match(html, /Missing labels/)
  assert.match(html, /Unavailable/)
})
