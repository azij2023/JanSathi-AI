import axios from 'axios'
import { matchesRecording } from '../utils/recognition'

const fallbackBaseUrl = 'http://127.0.0.1:8000'
const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()
const parsedSpeechTimeout = Number(import.meta.env.VITE_SPEECH_REQUEST_TIMEOUT_MS)
const speechTimeout = Number.isFinite(parsedSpeechTimeout) && parsedSpeechTimeout > 0
  ? parsedSpeechTimeout
  : 90_000
// Same-site cookies need matching loopback names even when the ports differ.
const endpoint = new URL(configuredBaseUrl || fallbackBaseUrl, window.location.origin)
const loopback = ['127.0.0.1', 'localhost']
if (loopback.includes(endpoint.hostname) && loopback.includes(window.location.hostname)) {
  endpoint.hostname = window.location.hostname
}
const baseURL = endpoint.href.replace(/\/+$/, '')

export const apiClient = axios.create({
  baseURL,
  timeout: 30_000,
  withCredentials: true,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

const speechClient = axios.create({
  baseURL,
  timeout: speechTimeout,
  headers: { Accept: 'application/json' },
})

function apiError(kind, status) {
  return Object.assign(new Error(kind), { kind, status })
}

function normalizeAxiosError(error) {
  if (axios.isCancel(error) || error?.code === 'ERR_CANCELED') {
    return apiError('cancelled')
  }
  if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') {
    return apiError('timeout')
  }

  const status = error?.response?.status
  if (status === 422) return apiError('validation', status)
  if (status >= 500) return apiError('server', status)
  if (status) return apiError('request', status)
  if (error?.request) return apiError('network', status)
  return apiError('unknown', status)
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(normalizeAxiosError(error)),
)

speechClient.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(normalizeAxiosError(error)),
)

function validateResponse(condition) {
  if (!condition) throw apiError('invalid-response')
}

export async function checkHealth({ signal } = {}) {
  const { data } = await apiClient.get('/health', { signal })
  validateResponse(data?.status === 'healthy' && typeof data.version === 'string')
  return data
}

export async function getSupportedLanguages({ signal } = {}) {
  const { data } = await apiClient.get('/api/v1/languages', { signal })
  const supportedIds = ['en', 'hi', 'hinglish']
  validateResponse(
    Array.isArray(data?.languages)
      && data.languages.length > 0
      && data.languages.every((language) => (
        supportedIds.includes(language.id) && typeof language.display_name === 'string'
      )),
  )
  return data
}

export function resetChat(sessionId, revision) {
  return apiClient.post('/api/v1/chat/reset', { session_id: sessionId, revision })
}

export async function listSessions(signal) {
  const { data } = await apiClient.get('/api/v1/sessions', { signal })
  validateResponse(Array.isArray(data?.sessions) && typeof data.enabled === 'boolean')
  return data
}

export async function saveProgress(id, signal) {
  const { data } = await apiClient.post('/api/v1/sessions/' + id + '/save', { consent: true }, { signal })
  validateResponse(data?.session_id === id && Number.isInteger(data.revision))
  return data
}

export async function resumeSession(id, signal) {
  const { data } = await apiClient.post('/api/v1/sessions/' + id + '/resume', {}, { signal })
  validateResponse(data?.session_id === id && Number.isInteger(data.revision) && typeof data.summary === 'string'
    && ['en', 'hi', 'hinglish'].includes(data.preferred_language))
  return data
}

export function deleteSession(id, signal) {
  return apiClient.delete('/api/v1/sessions/' + id, { signal })
}

export async function sendChatMessage(request, { signal } = {}) {
  const supportedIds = ['en', 'hi', 'hinglish']
  if (
    typeof request?.message !== 'string'
    || !request.message.trim()
    || request.message.length > 2000
    || !supportedIds.includes(request.language)
  ) {
    throw apiError('validation')
  }

  const { data, headers } = await apiClient.post('/api/v1/chat', {
    message: request.message,
    ...(request.approval && { approval: request.approval }),
    ...(request.selection && { selection: request.selection }),
    language: request.language,
    local_only: request.syntheticConsent !== true || !!request.selection,
    ...(request.syntheticConsent === true && !request.selection && { synthetic_consent: true }),
    session_id: request.session_id ?? null,
    revision: request.revision,
  }, { signal })

  validateResponse(
    data?.success === true
      && typeof data.session_id === 'string'
      && /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(data.session_id)
      && data.language === request.language
      && typeof data.response === 'string'
      && data.response.length > 0
      && typeof data.current_stage === 'string'
      && typeof data.is_mock === 'boolean'
      && typeof data.timestamp === 'string',
  )
  if (request.revision != null) {
    const revision = Number(headers['x-session-revision'])
    validateResponse(revision === request.revision + 1)
    return { ...data, revision }
  }
  return data
}

export async function transcribeAudio(audioBlob, language, signal, retryHindi = false) {
  const supportedIds = ['en', 'hi', 'hinglish', 'auto']
  if (!(audioBlob instanceof Blob) || audioBlob.size === 0 || !supportedIds.includes(language)) {
    throw apiError('validation')
  }

  const extension = audioBlob.type.includes('webm')
    ? 'webm'
    : audioBlob.type.includes('ogg')
      ? 'ogg'
      : audioBlob.type.includes('mp4')
        ? 'm4a'
        : 'wav'
  const body = new FormData()
  body.append('audio', audioBlob, `recording.${extension}`)
  body.append('language', language)
  if (retryHindi) body.append('retry_hindi', 'true')

  const { data } = await speechClient.post('/api/v1/transcribe', body, { signal })
  validateResponse(
    data?.success === true
      && typeof data.transcript === 'string'
      && (data.detected_language === null || typeof data.detected_language === 'string')
      && matchesRecording(data, language, retryHindi)
      && Number.isFinite(data.audio_duration_seconds)
      && Number.isFinite(data.processing_time_ms)
      && typeof data.speech_detected === 'boolean'
      && typeof data.model === 'string'
      && (data.language_probability === null || Number.isFinite(data.language_probability)),
  )
  return data
}

export async function getCaseReport(id, language, signal) {
  const { data } = await apiClient.get('/api/v1/sessions/' + encodeURIComponent(id) + '/report', {
    params: { language }, signal,
  })
  validateResponse(data?.metadata?.fictional === false && data.metadata.knowledge_mode !== 'demo'
    && data.metadata.report_schema_version === '1.0' && data.metadata.preferred_language === language
    && Array.isArray(data.checklist) && Array.isArray(data.requirements) && data.primary_action?.label
    && typeof data.spoken_summary === 'string')
  return data
}
