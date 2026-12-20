import axios from 'axios'

const fallbackBaseUrl = 'http://127.0.0.1:8000'
const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()

export const apiClient = axios.create({
  baseURL: (configuredBaseUrl || fallbackBaseUrl).replace(/\/+$/, ''),
  timeout: 30_000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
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

  const { data } = await apiClient.post('/api/v1/chat', {
    message: request.message,
    language: request.language,
    session_id: request.session_id ?? null,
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
  return data
}
