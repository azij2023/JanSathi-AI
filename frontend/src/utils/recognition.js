export const microphoneConstraints = {
  echoCancellation: { ideal: true },
  noiseSuppression: { ideal: true },
  autoGainControl: { ideal: true },
  channelCount: { ideal: 1 },
}

// Match the response to the recording that started this request.
export function matchesRecording(data, language, retry) {
  const forced = language === 'hi' || language === 'en'
  return data?.requested_language === language && data.task === 'transcribe'
    && data.hindi_retry === retry && (!retry || language === 'hi')
    && (!forced || (data.effective_language === language && data.detected_language === null))
    && (forced || data.detected_language === data.effective_language)
    && typeof data.output_script === 'string' && Array.isArray(data.review_reasons)
}

export function recognitionDetails(data, selected) {
  return {
    selected, requested: data.requested_language, effective: data.effective_language,
    detected: data.detected_language, task: data.task, model: data.model,
    script: data.output_script, ms: data.processing_time_ms, retry: data.hindi_retry,
    reasons: data.review_reasons,
  }
}
