import test from 'node:test'
import assert from 'node:assert/strict'
import { isCurrentQuestion } from '../src/utils/currentQuestion.js'

const question = { expected: { revision: 2, options: [{ value: 'yes' }] } }
for (const [label, last, revision, busy, visible] of [
  ['current', question, 2, false, true],
  ['superseded', {}, 2, false, false],
  ['saved at newer revision', question, 3, false, false],
  ['send in progress', question, 2, true, false],
  ['temporary session', question, null, false, false],
]) {
  test(label, () => assert.equal(isCurrentQuestion([question, last], question, revision, busy), visible))
}
