import test from 'node:test'
import assert from 'node:assert/strict'
import { appendTranscript, captureDetails, displayTranscript, transcriptTarget, matchesRecording, microphoneConstraints, recognitionDetails } from '../src/utils/recognition.js'

test('Roman display falls back to original for non-Hindi recordings', () => {
  assert.equal(displayTranscript('है', 'hai', 'original'), 'है')
  for (const mode of ['roman', 'both']) {
    assert.equal(displayTranscript('है', 'hai', mode), 'hai')
    assert.equal(displayTranscript('English', null, mode), 'English')
  }
})

test('capture metadata omits hardware identifiers and transcripts', () => {
  const capture = captureDetails({ getAudioTracks: () => [{ getSettings: () =>
    ({ deviceId: 'private', groupId: 'private', sampleRate: 48000, echoCancellation: false }) }] },
  { mimeType: 'audio/webm' })
  const details = recognitionDetails({ ...result, roman_transcript: 'private', signal: { rms: 0.003 },
    signal_warnings: ['low_volume'], retained_seconds: 0 }, 'hi', capture)
  assert.equal(details.capture.sampleRate, 48000)
  assert.equal(details.capture.echoCancellation, false)
  assert.equal(details.retained, 0)
  assert.deepEqual(details.warnings, ['low_volume'])
  assert.ok(!JSON.stringify(details).includes('private'))
})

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

test('switching languages or display never replaces a reviewed edit', () => {
  assert.equal(transcriptTarget({ fresh: false, edited: true, hasDraft: true }), 'preserve')
  assert.equal(transcriptTarget({ fresh: true, edited: true, hasDraft: true }), 'pending')
  assert.equal(transcriptTarget({ fresh: false, edited: false, pending: true }), 'pending')
  assert.equal(transcriptTarget({ fresh: true, edited: true, hasDraft: false }), 'editor')
})

test('effective model and fallback are distinct from microphone and reply settings', () => {
  const data = recognitionDetails({ ...result, requested_model: 'small', model: 'base' }, 'hi')
  assert.equal(data.model, 'base')
  assert.equal(data.requestedModel, 'small')
  assert.equal(data.selected, 'hi')
  assert.equal(data.effective, 'hi')
})

test('microphone enhancements are preferences and do not require specific hardware', () => {
  assert.deepEqual(microphoneConstraints.channelCount, { ideal: 1 })
  for (const key of ['echoCancellation', 'noiseSuppression', 'autoGainControl']) {
    assert.deepEqual(microphoneConstraints[key], { ideal: true })
  }
})

test('load timing and fallback identify the actual provider without inventing confidence', () => {
  const details = recognitionDetails({ model: 'base', requested_model: 'small',
    initialization_ms: 0, fallback_reason: 'small_initialization_failed' }, 'hi')
  assert.equal(details.initializationMs, 0)
  assert.equal(details.fallbackReason, 'small_initialization_failed')
  assert.equal(details.model, 'base')
  assert.equal(details.requestedModel, 'small')
  assert.equal(details.confidence, undefined)
})

test('Hinglish accepts the explicit Hindi head without claiming language detection', () => {
  const draft = { ...result, requested_language: 'hinglish', model: 'indic_multi_rnnt' }
  assert.ok(matchesRecording(draft, 'hinglish', false))
  assert.ok(matchesRecording({ ...draft, model: 'indic_hi' }, 'hinglish', false))
  assert.equal(matchesRecording({ ...draft, effective_language: 'en' }, 'hinglish', false), false)
  assert.equal(matchesRecording({ ...draft, detected_language: 'hi' }, 'hinglish', false), false)
  assert.equal(matchesRecording(draft, 'hi', false), false)
})

test('Hinglish still accepts the automatic Whisper route with real detection', () => {
  const draft = { ...result, requested_language: 'hinglish', detected_language: 'en', effective_language: 'en' }
  assert.ok(matchesRecording(draft, 'hinglish', false))
  assert.equal(matchesRecording({ ...draft, detected_language: null }, 'hinglish', false), false)
})

test('append keeps reviewed wording, decimals and negation', () => {
  assert.equal(appendTranscript('Mera beta hai', ' 1.5 lakh nahi hai').value, 'Mera beta hai. 1.5 lakh nahi hai')
  assert.equal(appendTranscript('मेरी बात', 'सुनें').value, 'मेरी बात। सुनें')
  assert.equal(appendTranscript('Edited!', 'New').value, 'Edited! New')
})

test('append rejects duplicates and overflow without truncation', () => {
  assert.equal(appendTranscript('Edited. New', 'New').error, 'duplicate')
  assert.equal(appendTranscript('x'.repeat(1997), 'y').value.length, 2000)
  assert.equal(appendTranscript('x'.repeat(1998), 'y').error, 'tooLong')
})


test('Hinglish Whisper fallback is explicitly Hindi with no detection claim', () => {
  const mixed = { ...result, requested_language: 'hinglish', effective_language: 'hi', detected_language: null }
  assert.ok(matchesRecording(mixed, 'hinglish', false))
  assert.equal(matchesRecording({ ...mixed, effective_language: 'ur' }, 'hinglish', false), false)
})
