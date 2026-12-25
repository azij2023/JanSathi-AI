export const microphoneConstraints = {
  echoCancellation: { ideal: true },
  noiseSuppression: { ideal: true },
  autoGainControl: { ideal: true },
  channelCount: { ideal: 1 },
}

// Match the response to the recording that started this request.
export function matchesRecording(data, language, retry) {
  const mixedHindi = language === 'hinglish' && (data?.detected_language === null || ['indic_multi_rnnt', 'indic_hi'].includes(data?.model))
  const forced = language === 'hi' || language === 'en' || mixedHindi
  return data?.requested_language === language && data.task === 'transcribe'
    && data.hindi_retry === retry && (!retry || language === 'hi')
    && (!forced || (data.effective_language === (mixedHindi ? 'hi' : language) && data.detected_language === null))
    && (forced || data.detected_language === data.effective_language)
    && typeof data.output_script === 'string' && Array.isArray(data.review_reasons)
}

export function captureDetails(stream, recorder) {
  const { sampleRate, channelCount, noiseSuppression, echoCancellation, autoGainControl } =
    stream.getAudioTracks?.()[0]?.getSettings?.() || {}
  return { sampleRate, channelCount, noiseSuppression, echoCancellation, autoGainControl,
    mimeType: recorder.mimeType, audioBitsPerSecond: recorder.audioBitsPerSecond }
}

export function displayTranscript(original, roman, display) {
  return display === 'original' || !roman ? original : roman
}

// A display change may re-render unedited speech. Only a new recording can
// offer to replace typed text, and that still needs explicit acceptance.
export function transcriptTarget({ fresh, edited, hasDraft, pending }) {
  if (!fresh && edited) return 'preserve'
  return (fresh && hasDraft) || pending ? 'pending' : 'editor'
}

export function recognitionDetails(data, selected, capture) {
  return {
    selected, requested: data.requested_language, effective: data.effective_language,
    detected: data.detected_language, task: data.task, model: data.model,
    script: data.output_script, ms: data.processing_time_ms, retry: data.hindi_retry,
    reasons: data.review_reasons,
    ...(data.initialization_ms != null && { initializationMs: data.initialization_ms }),
    ...(data.fallback_reason && { fallbackReason: data.fallback_reason }),
    ...(data.hindi_retry_model === 'small' && { retryModel: 'Small' }),
    ...(data.requested_model && { requestedModel: data.requested_model }),
    ...(data.signal && { signal: data.signal, capture, retained: data.retained_seconds,
      outcome: data.outcome, warnings: data.signal_warnings || [] }),
  }
}

export function appendTranscript(draft, transcript, limit = 2000) {
  const text = transcript.trim()
  const base = draft.trimEnd()
  const tail = base.slice(-text.length)
  if (!text || (tail === text && (!base.slice(0, -text.length) || /\s$/.test(base.slice(0, -text.length))))) {
    return { error: 'duplicate' }
  }
  const separator = !base ? '' : /[.!?।,:;…]$/.test(base) ? ' ' : /[\u0900-\u097f]$/.test(base) ? '। ' : '. '
  const value = base + separator + text
  return value.length > limit ? { error: 'tooLong' } : { value }
}
