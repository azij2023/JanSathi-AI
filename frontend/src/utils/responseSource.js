const labels = {
  local: ['Local rule-based processing', 'स्थानीय नियमों से तैयार', 'Local rules se bana jawab'],
  restored: ['Saved information', 'सहेजी गई जानकारी', 'Save ki gayi jaankari'],
  fallback: ['Local fallback response', 'स्थानीय वैकल्पिक जवाब', 'Local fallback jawab'],
  semantic: ['Groq intent analysis · local reply', 'Groq से आशय की पहचान · स्थानीय जवाब', 'Groq se intent ki pehchaan · local jawab'],
}

export function responseSource(message, t) {
  if (message.route === 'groq_hybrid') return `Groq · ${message.model} · local review`
  if (message.route === 'simulated') return 'Simulated interpretation · no Groq request'
  if (message.reason === 'invalid') return 'Local fallback · invalid interpretation · no changes'
  if (message.reason === 'cooldown') return 'Local fallback · Groq cooldown · review again or continue locally'
  if (message.reason === 'unsupported_evidence') return 'Local fallback · interpretation rejected · unsupported evidence'
  if (message.reason) return `Local processing · ${message.reason.replaceAll('_', ' ')}`
  if (message.route === 'local_review') return ['Local contextual reply', 'स्थानीय संदर्भ से उत्तर', 'Pichhli baat ke hisaab se local jawab'][t.sourceLanguage ?? 0]
  if (t.routes?.[message.route]) return t.routes[message.route]
  const type = message.restored ? 'restored' : ({
    contextual: 'local', deterministic: 'local', deterministic_fallback: 'fallback',
    local_fallback: 'fallback', groq_semantic_intent: 'semantic',
  })[message.route]
  return labels[type]?.[t.sourceLanguage ?? 0] ?? (message.isMock ? t.backendMockLabel : t.liveAiLabel)
}
