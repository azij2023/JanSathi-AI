import test from 'node:test'
import assert from 'node:assert/strict'
import { formatIndicator, previewEnabled, selectExample } from '../src/dev/preview.js'

test('requires explicit local development preview', () => {
  const local = { hostname: 'localhost', search: '?documents=fictional' }
  assert.equal(previewEnabled(true, local), true)
  assert.equal(previewEnabled(false, local), false)
  assert.equal(previewEnabled(true, { ...local, hostname: 'example.com' }), false)
  assert.equal(previewEnabled(true, { ...local, search: '' }), false)
})

test('clearing the selection removes prior readiness and rejects non-demo data', () => {
  const example = { fictional: true, readiness: {}, basis: 'self_report', items: [{}] }
  assert.equal(selectExample([example], 0), example)
  assert.equal(selectExample([example], -1), null)
  assert.equal(selectExample([{ ...example, fictional: false }], 0), null)
})

test('uses backend percentage and suppresses unresolved completion', () => {
  const t = { notAssessed: 'Not assessed', provisional: 'Provisional', open: 'open', na: 'N/A' }
  const metric = { numerator: 3, denominator: 3, percentage: 100, status: 'assessed' }
  assert.equal(formatIndicator(metric, t), '3/3 · 100%')
  assert.equal(formatIndicator({ ...metric, unresolved: 2 }, t), 'Provisional · 3/3 · 2 open')
  assert.equal(formatIndicator(null, t), t.notAssessed)
  assert.equal(formatIndicator({ status: 'not_applicable' }, t), t.na)
})
