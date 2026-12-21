const DEVANAGARI_PATTERN = /[\u0900-\u097f]/u
const ROMANIZED_HINDI_WORDS = new Set([
  'aap', 'abhi', 'aur', 'bataiye', 'beta', 'hai', 'hain', 'hoon', 'ka', 'kaise',
  'kar', 'karein', 'kya', 'ke', 'ki', 'liye', 'mein', 'mera', 'meri', 'mujhe',
  'nahi', 'nahin', 'par', 'raha', 'rahi', 'sakta', 'saktee', 'se', 'theek',
  'unka', 'unki', 'karo', 'chahiye', 'madad', 'padhai', 'yojana', 'namaste',
])

export function detectSpeechLocale(text, language = 'en') {
  if (language === 'hi' || DEVANAGARI_PATTERN.test(text || '')) return 'hi-IN'
  if (language !== 'hinglish') return 'en-IN'

  const words = String(text || '').toLocaleLowerCase().match(/[a-z]+/g) || []
  const romanizedCount = words.filter((word) => ROMANIZED_HINDI_WORDS.has(word)).length
  return romanizedCount > 0 && romanizedCount / Math.max(words.length, 1) >= 0.08 ? 'hi-IN' : 'en-IN'
}

function localeMatches(voice, targetLocale) {
  const voiceLanguage = String(voice?.lang || '').toLowerCase()
  return targetLocale.startsWith('hi-')
    ? voiceLanguage === 'hi' || voiceLanguage.startsWith('hi-')
    : voiceLanguage === 'en' || voiceLanguage.startsWith('en-')
}

function rankVoice(voice, targetLocale) {
  const voiceLanguage = String(voice?.lang || '').toLowerCase()
  const exactLocale = voiceLanguage === targetLocale.toLowerCase() ? 0 : 1
  const localFirst = voice?.localService === true ? 0 : 1
  return [localFirst, exactLocale, voice?.default ? 0 : 1]
}

function compareRank(left, right, targetLocale) {
  const leftRank = rankVoice(left, targetLocale)
  const rightRank = rankVoice(right, targetLocale)
  return leftRank[0] - rightRank[0] || leftRank[1] - rightRank[1] || leftRank[2] - rightRank[2]
}

export function selectSpeechVoice(voices, language, text, { voiceURI, allowRemote = false } = {}) {
  const targetLocale = detectSpeechLocale(text, language)
  const compatible = (voices || []).filter((voice) => localeMatches(voice, targetLocale))
  const local = compatible.filter((voice) => voice.localService === true)
  const remote = compatible.filter((voice) => voice.localService !== true)

  if (voiceURI) {
    const chosen = compatible.find((voice) => voice.voiceURI === voiceURI)
    if (!chosen) return { voice: null, targetLocale, reason: 'voice-language-mismatch' }
    if (chosen.localService !== true && !allowRemote) return { voice: null, targetLocale, reason: 'remote-consent-required' }
    return { voice: chosen, targetLocale, reason: null }
  }

  if (local.length) {
    local.sort((left, right) => compareRank(left, right, targetLocale))
    return { voice: local[0], targetLocale, reason: null }
  }
  if (remote.length && allowRemote) {
    remote.sort((left, right) => compareRank(left, right, targetLocale))
    return { voice: remote[0], targetLocale, reason: null }
  }
  if (remote.length) return { voice: null, targetLocale, reason: 'remote-consent-required' }
  return { voice: null, targetLocale, reason: 'voice-unavailable' }
}
