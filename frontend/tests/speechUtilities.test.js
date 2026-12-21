import test from 'node:test'
import assert from 'node:assert/strict'
import { formatSpeechText } from '../src/utils/speechFormatter.js'
import { detectSpeechLocale, selectSpeechVoice } from '../src/utils/speechLanguage.js'

test('speech formatting removes Markdown and URLs while retaining meaning and disclaimers', () => {
  const formatted = formatSpeechText('## Important\n- **Do not** submit an application yet.\n- [Read more](https://example.test/path) [Source 1]', 'en')
  assert.match(formatted, /Do not submit an application yet/)
  assert.match(formatted, /Read more/)
  assert.match(formatted, /source 1/i)
  assert.doesNotMatch(formatted, /https:\/\//)
  assert.doesNotMatch(formatted, /\*\*/)
})

test('Indian currency is spoken in Indian grouping for English and Hindi', () => {
  assert.equal(formatSpeechText('The amount is ₹1,50,000.', 'en'), 'The amount is one lakh fifty thousand rupees.')
  assert.equal(formatSpeechText('राशि ₹1,50,000 है।', 'hi'), 'राशि एक लाख पचास हज़ार रुपये है।')
})

test('percentages use natural English and Hindi number words including Hindi digits', () => {
  assert.equal(formatSpeechText('Marks are 78%.', 'en'), 'Marks are seventy-eight percent.')
  assert.equal(formatSpeechText('अंक ७८% हैं।', 'hi'), 'अंक अठहत्तर प्रतिशत हैं।')
})

test('abbreviations and common symbols are simplified without dropping negative language', () => {
  const formatted = formatSpeechText('The result is not final, e.g. documents may be missing, etc.', 'en')
  assert.equal(formatted, 'The result is not final, for example documents may be missing, and so on')
})

test('empty and non-string content produces no utterance text', () => {
  assert.equal(formatSpeechText('  \n ', 'en'), '')
  assert.equal(formatSpeechText(null, 'hi'), '')
})

const voices = [
  { name: 'English remote', lang: 'en-IN', voiceURI: 'remote-en-in', localService: false, default: true },
  { name: 'English local US', lang: 'en-US', voiceURI: 'local-en-us', localService: true, default: true },
  { name: 'English local India', lang: 'en-IN', voiceURI: 'local-en-in', localService: true, default: false },
  { name: 'Hindi remote', lang: 'hi-IN', voiceURI: 'remote-hi-in', localService: false, default: true },
]

test('English voice selection prefers compatible local Indian English', () => {
  const selected = selectSpeechVoice(voices, 'en', 'Hello there')
  assert.equal(selected.voice.voiceURI, 'local-en-in')
  assert.equal(selected.targetLocale, 'en-IN')
})

test('Hindi voice selection never silently falls back to English or remote', () => {
  const noHindi = selectSpeechVoice(voices.filter((voice) => voice.lang.startsWith('en')), 'hi', 'नमस्ते')
  assert.equal(noHindi.voice, null)
  assert.equal(noHindi.reason, 'voice-unavailable')

  const remoteHindi = selectSpeechVoice(voices, 'hi', 'नमस्ते')
  assert.equal(remoteHindi.reason, 'remote-consent-required')
  assert.equal(selectSpeechVoice(voices, 'hi', 'नमस्ते', { allowRemote: true }).voice.voiceURI, 'remote-hi-in')
})

test('explicitly selected incompatible voices are rejected', () => {
  const result = selectSpeechVoice(voices, 'hi', 'नमस्ते', { voiceURI: 'local-en-in', allowRemote: true })
  assert.equal(result.voice, null)
  assert.equal(result.reason, 'voice-language-mismatch')
})

test('Hinglish locale follows Devanagari and Romanized Hindi cues, not a fake Hinglish locale', () => {
  assert.equal(detectSpeechLocale('Main aapki help karta hoon', 'hinglish'), 'hi-IN')
  assert.equal(detectSpeechLocale('I can help with that', 'hinglish'), 'en-IN')
  assert.equal(detectSpeechLocale('मैं सहायता कर सकता हूँ', 'hinglish'), 'hi-IN')
})
