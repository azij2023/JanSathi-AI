import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { after, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'
import { previewEnabled } from '../src/dev/preview.js'
import { reportKey } from '../src/services/report.js'

const vite = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
after(() => vite.close())
globalThis.window = { location: new URL('http://localhost:5173/') }
const api = await vite.ssrLoadModule('/src/services/api.js')
const { ChatContext } = await vite.ssrLoadModule('/src/hooks/useChat.js')
const { default: Page, ReportState } = await vite.ssrLoadModule('/src/pages/ReportPage.jsx')
const example = key => JSON.parse(readFileSync(new URL('../../evaluation/step17_examples/' + key + '.json', import.meta.url)))
const render = props => renderToStaticMarkup(createElement(ReportState, { language: 'en', ...props }))

test('empty, loading and failed reports have no stale action or export', () => {
  const empty = renderToStaticMarkup(createElement(MemoryRouter, null,
    createElement(ChatContext.Provider, { value: {} }, createElement(Page, { language: 'en' }))))
  assert.match(empty, /No report has been generated/)
  assert.match(empty, /Saved applications/)
  assert.match(render({}), /Preparing your report/)
  assert.match(render({ error: true }), /Report unavailable/)
  assert.doesNotMatch(empty + render({}) + render({ error: true }), /Print|FICTIONAL/)
})

test('all languages retain fictional warning, voice controls, source quotes and mock heading', () => {
  for (const key of ['en', 'hi', 'hinglish']) {
    const data = example(key)
    const html = render({ data })
    assert.ok(html.includes(data.metadata.warning))
    assert.ok(html.includes(data.mock_application.heading))
    assert.ok(html.includes(data.evidence[0].original_text))
    assert.ok(html.includes(data.authority_disclaimer))
    assert.ok(html.includes('₹3,50,000') && html.includes('5/5 · 100%'))
  }
  const html = render({ data: example('en') })
  for (const label of ['Print / Save as PDF', 'Read summary aloud', 'Stop speaking', 'Document readiness',
    'Information completeness', 'Evidence coverage', 'Document status completeness']) assert.ok(html.includes(label))
})

test('provisional count, substitution and exemption display without a double penalty', () => {
  const html = render({ data: example('incomplete') })
  assert.ok(html.includes('Provisional · 3/3 · 2 unresolved'))
  assert.doesNotMatch(html, /100%/)
  assert.match(render({ data: example('alternative') }), /Alternative used/)
  assert.match(render({ data: example('exemption') }), /Exempt/)
})

test('changing session, language, turn, revision, refresh or restart discards previous report', () => {
  const chat = { sessionId: 'a', saved: { revision: 1 }, messages: [{ id: 2 }] }
  const original = reportKey(chat, 'hi', 0)
  for (const update of [{ sessionId: 'b' }, { workspaceKey: 2 }, { saved: { revision: 2 } }, { messages: [] }]) {
    assert.notEqual(reportKey({ ...chat, ...update }, 'hi', 0), original)
  }
  assert.notEqual(reportKey(chat, 'en', 0), original)
  assert.notEqual(reportKey(chat, 'hi', 1), original)
})

test('credentialed request rejects cancelled, mismatched language and fictional reports', async () => {
  let data = example('en')
  api.apiClient.defaults.adapter = async config => {
    assert.equal(config.params.language, 'hi')
    assert.ok(config.withCredentials && config.url.endsWith('/id/report'))
    return { status: 200, headers: {}, data }
  }
  await assert.rejects(api.getCaseReport('id', 'hi'))
  data = example('hi')
  await assert.rejects(api.getCaseReport('id', 'hi'))
  data = { metadata: { fictional: false, knowledge_mode: 'unavailable', report_schema_version: '1.0', preferred_language: 'hi' },
    checklist: [], requirements: [], primary_action: { label: 'Review' }, spoken_summary: 'Test' }
  const controller = new AbortController()
  const pending = api.getCaseReport('id', 'hi', controller.signal)
  controller.abort()
  await assert.rejects(pending)
  assert.deepEqual(await api.getCaseReport('id', 'hi'), data)
})

test('preview needs dev, loopback and explicit fictional report parameter', () => {
  const enabled = (dev, url) => previewEnabled(dev, new URL(url), 'report')
  assert.equal(enabled(true, 'http://localhost/?report=fictional'), true)
  assert.equal(enabled(false, 'http://localhost/?report=fictional'), false)
  assert.equal(enabled(true, 'http://localhost/?documents=fictional'), false)
  assert.equal(enabled(true, 'https://example.org/?report=fictional'), false)
})

test('print and narrow layout retain wrapping, row boundaries and A4', () => {
  const css = readFileSync(new URL('../src/components/report/report.css', import.meta.url), 'utf8')
  assert.match(css, /max-width: 640px/)
  assert.match(css, /overflow-wrap: anywhere/)
  assert.match(css, /size: A4 portrait/)
  assert.match(css, /break-inside: avoid/)
  assert.match(css, /table-header-group/)
})
