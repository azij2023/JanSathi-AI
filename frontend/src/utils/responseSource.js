const labels = {
  local: ['Local rule-based processing', 'स्थानीय नियमों से तैयार', 'Local rules se bana jawab'],
  restored: ['Saved information', 'सहेजी गई जानकारी', 'Save ki gayi jaankari'],
  fallback: ['Local fallback response', 'स्थानीय वैकल्पिक जवाब', 'Local fallback jawab'],
  semantic: ['Groq intent analysis · local reply', 'Groq से आशय की पहचान · स्थानीय जवाब', 'Groq se intent ki pehchaan · local jawab'],
}

export function responseSource(message, t) {
  if (t.routes?.[message.route]) return t.routes[message.route]
  const type = message.restored ? 'restored' : ({
    contextual: 'local', deterministic: 'local', deterministic_fallback: 'fallback',
    local_fallback: 'fallback', groq_semantic_intent: 'semantic',
  })[message.route]
  return labels[type]?.[t.sourceLanguage ?? 0] ?? (message.isMock ? t.backendMockLabel : t.liveAiLabel)
}
