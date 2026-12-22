import assert from 'node:assert/strict'
import test from 'node:test'
import { demoClient } from '../src/dev/demoClient.js'

const signal = new AbortController().signal
const message = { language: 'hi', message: 'छात्रवृत्ति', session_id: 'citizen', revision: 22 }

function harness(overrides = {}) {
  const calls = []
  let count = 0
  const client = demoClient({
    async post(url, body) {
      calls.push({ url, body })
      if (url.endsWith('/start')) return { data: { session_id: 'demo-' + ++count } }
      const report = {
        metadata: { knowledge_mode: 'demo', fictional: true, warning: 'Demo', preferred_language: 'hi',
          report_revision: 1, ...overrides },
        checklist: [], evidence: [],
      }
      if (url.endsWith('/report')) return { data: report }
      return { data: { session_id: body.session_id, language: 'hi', response: 'उत्तर',
        journey: { knowledge_mode: 'demo', report } } }
    },
  })
  return { calls, client }
}

test('demo session never reuses the normal reference or saved revision', async () => {
  const { calls, client } = harness()
  await client.send(message, { signal })
  await client.send(message, { signal })
  await client.report('hi', 1, signal)
  client.clear()
  await client.send(message, { signal })
  assert.deepEqual(calls.map(c => c.url), ['start', 'chat', 'chat', 'report', 'reset', 'start', 'chat']
    .map(p => '/api/v1/demo/' + p))
  assert.deepEqual(calls[1].body, { message: message.message, language: 'hi', session_id: 'demo-1' })
  assert.deepEqual(calls[4].body, { session_id: 'demo-1' })
  assert.equal(calls[6].body.session_id, 'demo-2')
})

test('reject stale revisions and incorrect report language', async () => {
  const { client } = harness()
  await client.send(message, { signal })
  await assert.rejects(client.report('hi', 2, signal), { kind: 'invalid-response' })
  await assert.rejects(client.report('en', 1, signal), { kind: 'invalid-response' })
})

test('withhold reports outside demo scope or without a warning', async () => {
  for (const data of [{ fictional: false }, { warning: '' }, { knowledge_mode: 'approved' }]) {
    const { client } = harness(data)
    await assert.rejects(client.send(message, { signal }), { kind: 'invalid-response' })
  }
})

test('discard an abandoned start before any message can be sent', async () => {
  const { client, calls } = harness()
  await assert.rejects(client.send(message, { signal: AbortSignal.abort() }))
  assert.equal(calls.length, 1)
})
