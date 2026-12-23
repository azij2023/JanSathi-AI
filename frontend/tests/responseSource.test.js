import test from 'node:test'
import assert from 'node:assert/strict'
import { responseSource } from '../src/utils/responseSource.js'

for (const [route, expected] of [
  ['deterministic', 'Local rule-based processing'],
  ['contextual', 'Local rule-based processing'],
  ['groq_semantic_intent', 'Groq intent analysis · local reply'],
  ['deterministic_fallback', 'Local fallback response'],
]) test(route, () => assert.equal(responseSource({ route, isMock: true }, {}), expected))

test('restored and demo labels remain distinct', () => {
  assert.equal(responseSource({ restored: true }, {}), 'Saved information')
  assert.equal(responseSource({ route: 'contextual' }, { routes: { contextual: 'Demo' } }), 'Demo')
  assert.match(responseSource({ route: 'deterministic' }, { sourceLanguage: 1 }), /स्थानीय/)
})
