import test from 'node:test'
import assert from 'node:assert/strict'
import { conversationText } from '../src/utils/conversationText.js'
import { translations } from '../src/i18n/translations.js'

test('copy includes the entire chat in order and omits internal fields', () => {
  const messages = Array.from({ length: 50 }, (_, i) => ({
    id: 'private', role: i % 2 ? 'assistant' : 'citizen', text: `Line ${i}\nअगली पंक्ति`, route: 'internal',
  }))
  const text = conversationText(messages, translations.en)
  const parts = text.split('\n\n')
  assert.equal(parts.length, 51)
  assert.equal(parts[0], 'JanSathi · prototype: ' + translations.en.welcome)
  assert.equal(parts[1], 'You: Line 0\nअगली पंक्ति')
  assert.equal(parts[50], 'JanSathi · prototype: Line 49\nअगली पंक्ति')
  assert.doesNotMatch(text, /private|internal/)
})

test('demo copies retain the warning and localized speaker labels', () => {
  const messages = [{ role: 'citizen', text: 'हाँ' }]
  for (const t of [translations.en, translations.hi, translations.hinglish]) {
    assert.equal(conversationText(messages, { ...t, warning: 'Demo' }),
      `Demo\n\n${t.assistantLabel}: ${t.welcome}\n\n${t.youLabel}: हाँ`)
    assert.equal(conversationText([], t), `${t.assistantLabel}: ${t.welcome}`)
  }
})
