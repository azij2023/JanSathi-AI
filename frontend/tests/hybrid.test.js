import test from 'node:test'
import assert from 'node:assert/strict'
import { responseSource } from '../src/utils/responseSource.js'

test('hybrid attribution is specific to the current message', () => {
  const label = responseSource({ route: 'groq_hybrid', model: 'openai/gpt-oss-20b' }, {})
  assert.match(label, /Groq.*openai\/gpt-oss-20b/)
  assert.match(responseSource({ route: 'local_review' }, {}), /Local/)
})

test('simulation and failure labels cannot claim live interpretation', () => {
  assert.match(responseSource({ route: 'simulated' }, {}), /Simulated/)
  assert.match(responseSource({ route: 'local_fallback', reason: 'rate_limit' }, {}), /Local.*rate limit/)
})

test('rejected interpretation distinguishes local fallback from successful review', () => {
  const label = responseSource({ route: 'local_fallback', reason: 'unsupported_evidence' }, {})
  assert.match(label, /Local fallback.*rejected.*unsupported evidence/)
})
