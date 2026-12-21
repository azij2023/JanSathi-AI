import assert from 'node:assert/strict'
import { after, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'
import { progressTranslations } from '../src/i18n/progress.js'

const vite = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' })
after(() => vite.close())
globalThis.window = { location: new URL('http://localhost:5173/') }
const { ChatContext } = await vite.ssrLoadModule('/src/hooks/useChat.js')
const { default: Panel } = await vite.ssrLoadModule('/src/components/assistant/SavedSessionsPanel.jsx')
const api = await vite.ssrLoadModule('/src/services/api.js')

function render(language, state) {
  return renderToStaticMarkup(createElement(ChatContext.Provider, { value: state }, createElement(Panel, { language })))
}

test('save requires a completed first turn and disappears after consent', () => {
  assert.match(render('en', {}), /disabled=""/)
  assert.doesNotMatch(render('en', { sessionId: 'id' }), /disabled=""/)
  const saved = render('en', { sessionId: 'id', saved: { expiresAt: '2026-12-31T00:00:00Z' } })
  assert.doesNotMatch(saved, /Save progress/)
  assert.match(saved, /Changes save automatically/)
  assert.match(saved, /Saved applications/)
})

test('all languages have save, resume, delete, warning and configured retention copy', () => {
  for (const [language, t] of Object.entries(progressTranslations)) {
    const html = render(language, { sessionId: 'id' })
    assert.ok(html.includes(t.save) && html.includes(t.list))
    assert.ok(t.resume && t.delete && t.warning && t.skip && t.start)
    assert.ok(t.consent(13).includes('13'))
  }
})

test('cookie requests preserve same-site loopback, send consent only on save and forward revisions', async () => {
  const requests = []
  const sid = '00000000-0000-4000-8000-000000000001'
  api.apiClient.defaults.adapter = async config => {
    requests.push(config)
    return { status: 200, headers: { 'x-session-revision': '4' }, data: {
      session_id: sid, revision: 3, preferred_language: 'en', summary: 'Saved progress',
      success: true, language: 'en', is_mock: true, current_stage: 'confirmation',
      response: 'Recorded', timestamp: '2026-12-21', sessions: [], enabled: true,
    } }
  }
  await api.listSessions()
  await api.saveProgress(sid)
  await api.resumeSession(sid)
  const result = await api.sendChatMessage({ message: 'yes', language: 'en', session_id: sid, revision: 3 })
  await api.resetChat(sid, 4)
  await api.deleteSession(sid)
  assert.equal(result.revision, 4)
  assert.deepEqual(requests.map(r => r.method), ['get', 'post', 'post', 'post', 'post', 'delete'])
  assert.equal(requests.filter(r => r.data?.includes('consent')).length, 1)
  assert.equal(JSON.parse(requests[1].data).consent, true)
  assert.equal(JSON.parse(requests[3].data).revision, 3)
  assert.equal(JSON.parse(requests[4].data).revision, 4)
  assert.ok(requests.every(r => r.withCredentials && !r.headers.Authorization && !r.url.includes('?')))
  assert.equal(new URL(requests[0].baseURL).hostname, 'localhost')
})
