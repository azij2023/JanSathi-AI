import test from 'node:test'
import assert from 'node:assert/strict'
import { matchesRecording, microphoneConstraints, recognitionDetails } from '../src/utils/recognition.js'

const result = {
  requested_language: 'hi', effective_language: 'hi', detected_language: null, task: 'transcribe',
  output_script: 'Arabic', review_reasons: ['unexpected_script'], hindi_retry: false,
  transcript: 'draft', audio: 'audio', model: 'base', processing_time_ms: 99,
}

test('a different request, effective language or translation cannot populate a Hindi draft', () => {
  assert.ok(matchesRecording(result, 'hi', false))
  for (const change of [{ requested_language: 'auto' }, { effective_language: 'ur' },
    { detected_language: 'hi' }, { task: 'translate' }, { hindi_retry: true }]) {
    assert.equal(matchesRecording({ ...result, ...change }, 'hi', false), false)
  }
})

test('automatic decoding and explicit retry remain distinct', () => {
  const auto = { ...result, requested_language: 'auto', detected_language: 'ur', effective_language: 'ur' }
  assert.ok(matchesRecording(auto, 'auto', false))
  assert.equal(matchesRecording(auto, 'hi', true), false)
  assert.ok(matchesRecording({ ...result, hindi_retry: true }, 'hi', true))
})

test('speech diagnostics contain metadata only', () => {
  const data = recognitionDetails({ ...result, hindi_retry: true }, 'auto')
  assert.deepEqual(data, { selected: 'auto', requested: 'hi', effective: 'hi', detected: null,
    task: 'transcribe', script: 'Arabic', ms: 99, model: 'base', retry: true, reasons: ['unexpected_script'] })
})

test('microphone enhancements are preferences and do not require specific hardware', () => {
  assert.deepEqual(microphoneConstraints.channelCount, { ideal: 1 })
  for (const key of ['echoCancellation', 'noiseSuppression', 'autoGainControl']) {
    assert.deepEqual(microphoneConstraints[key], { ideal: true })
  }
})
