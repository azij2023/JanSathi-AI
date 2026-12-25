import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ChatContext } from './useChat'
import { apiClient, sendChatMessage, resetChat, saveProgress, resumeSession, deleteSession } from '../services/api'

function newMessageId() {
  return crypto.randomUUID()
}

export function ChatProvider({ children, demo = null }) {
  const [pilot, setPilot] = useState(null)
  const hybridAvailable = pilot?.enabled === true
  const [syntheticConsent, setSyntheticConsent] = useState(false)
  const [journey, setJourney] = useState(null)
  const [workspaceKey, setWorkspaceKey] = useState(0)
  const [saved, setSaved] = useState(null)
  const [progressBusy, setProgressBusy] = useState(false)
  const [messages, setMessages] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [errorCode, setErrorCode] = useState(null)
  const [retryDraft, setRetryDraft] = useState(null)
  const controllerRef = useRef(null)
  const generationRef = useRef(0)
  const processingRef = useRef(false)

  const clearActive = useCallback((reason = null) => {
    setSyntheticConsent(false)
    generationRef.current += 1
    setWorkspaceKey(generationRef.current)
    controllerRef.current?.abort()
    controllerRef.current = null
    processingRef.current = false
    setIsProcessing(false)
    setMessages([])
    setJourney(null)
    setSaved(null)
    setProgressBusy(false)
    setSessionId(null)
    setRetryDraft(null)
    setErrorCode(reason)
  }, [])

  const checkPilot = useCallback(async () => {
    try {
      const { data } = await apiClient.get('/api/v1/citizen-intelligence')
      setPilot(data)
      if (!data.enabled) setSyntheticConsent(false)
    } catch {
      setPilot(null)
      setSyntheticConsent(false)
    }
  }, [])

  useEffect(() => {
    if (demo) return
    let active = true
    let previous
    async function checkScope() {
      try {
        const { data } = await apiClient.get('/api/v1/citizen-context', { withCredentials: false })
        if (!active) return
        const key = JSON.stringify([data.mode, data.version])
        if (previous && previous !== key) clearActive('stale')
        previous = key
      } catch {
        // Report export and storage also verify scope on each request.
      }
    }
    const initialPilotCheck = setTimeout(checkPilot, 0)
    window.addEventListener('focus', checkPilot)
    checkScope()
    window.addEventListener('focus', checkScope)
    window.addEventListener('pageshow', checkScope)
    const timer = setInterval(checkScope, 5000)
    return () => {
      active = false
      clearTimeout(initialPilotCheck)
      window.removeEventListener('focus', checkPilot)
      clearInterval(timer)
      window.removeEventListener('focus', checkScope)
      window.removeEventListener('pageshow', checkScope)
    }
  }, [demo, clearActive, checkPilot])

  useEffect(() => {
    if (!saved) return
    let timer
    function checkExpiry() {
      clearTimeout(timer)
      const remaining = Date.parse(saved.expiresAt) - Date.now()
      if (remaining <= 0) clearActive('expired')
      else timer = setTimeout(checkExpiry, Math.min(remaining, 2_000_000_000))
    }
    checkExpiry()
    document.addEventListener('visibilitychange', checkExpiry)
    return () => {
      clearTimeout(timer)
      document.removeEventListener('visibilitychange', checkExpiry)
    }
  }, [saved, clearActive])

  useEffect(() => {
    if (!demo) return
    return () => {
      generationRef.current += 1
      controllerRef.current?.abort()
      demo.clear()
    }
  }, [demo])

  const runRequest = useCallback(async ({ message, language, citizenMessageId, selection, approval }) => {
    const generation = generationRef.current
    const controller = new AbortController()
    controllerRef.current = controller
    processingRef.current = true
    setIsProcessing(true)
    setErrorCode(null)

    try {
      if (demo && !selection) setJourney(null)
      const response = await (demo?.send ?? sendChatMessage)({
        message,
        language,
        approval,
        syntheticConsent: !demo && hybridAvailable && syntheticConsent && !selection && (!pilot?.voice || !!approval),
        session_id: sessionId,
        revision: saved?.revision,
        selection,
      }, { signal: controller.signal })

      if (generation !== generationRef.current) return

      if (response.revision) setSaved(previous => ({ ...previous, revision: response.revision }))
      if (demo) setJourney(response.journey)
      setSessionId(response.session_id)
      setMessages((current) => [
        ...current.map((item) => (
          item.id === citizenMessageId ? { ...item, delivery: 'sent' } : item
        )),
        {
          id: newMessageId(),
          role: 'assistant',
          text: response.response,
          scholarship: response.public_scholarship,
          expected: response.expected_answer,
          isMock: response.is_mock,
          reason: response.processing_reason,
          model: response.processing_model,
          route: response.journey?.processing_route ?? response.processing_route,
          prepared: !demo && selection?.value === 'summary',
          language: response.language,
        },
      ])
      setRetryDraft(null)
    } catch (error) {
      if (generation !== generationRef.current || error.kind === 'cancelled') return
      setMessages((current) => current.map((item) => (
        item.id === citizenMessageId ? { ...item, delivery: 'failed' } : item
      )))
      setRetryDraft({ id: citizenMessageId, message, language, selection })
      if (selection && error.status === 409) {
        setRetryDraft(null)
        setErrorCode('stale')
      } else if ((demo || saved) && [404, 409].includes(error.status)) {
        demo?.clear()
        clearActive(error.status === 404 ? 'expired' : 'stale')
      } else setErrorCode(error.kind || 'unknown')
    } finally {
      if (!demo && syntheticConsent) await checkPilot()
      if (generation === generationRef.current) {
        processingRef.current = false
        setIsProcessing(false)
        controllerRef.current = null
      }
    }
  }, [sessionId, saved, clearActive, demo, hybridAvailable, pilot, syntheticConsent, checkPilot])

  const sendMessage = useCallback((message, language, selection, approval) => {
    if (processingRef.current) return false
    if (typeof message !== 'string' || !message.trim()) {
      setErrorCode('empty')
      return false
    }
    if (message.length > 2000) {
      setErrorCode('too-long')
      return false
    }

    const citizenMessageId = newMessageId()
    setMessages((current) => [...current, {
      id: citizenMessageId,
      role: 'citizen',
      text: message,
      delivery: 'pending',
    }])
    setRetryDraft({ id: citizenMessageId, message, language, selection })
    void runRequest({ message, language, citizenMessageId, selection, approval })
    return true
  }, [runRequest])

  const retryMessage = useCallback(() => {
    if (!retryDraft || processingRef.current) return false
    void runRequest({
      message: retryDraft.message,
      selection: retryDraft.selection,
      language: retryDraft.language,
      citizenMessageId: retryDraft.id,
    })
    return true
  }, [retryDraft, runRequest])

  const restartConversation = useCallback(() => {
    clearActive()
    if (demo) demo.clear()
    else if (sessionId) void resetChat(sessionId, saved?.revision).catch(() => {
      // An abandoned temporary session expires on the server.
    })
  }, [sessionId, saved, clearActive, demo])

  const changeProgress = useCallback(async (action, id) => {
    if (demo) return false
    if (processingRef.current) return false
    const generation = generationRef.current
    const controller = new AbortController()
    controllerRef.current = controller
    processingRef.current = true
    setProgressBusy(true)
    try {
      const operation = { save: saveProgress, resume: resumeSession, delete: deleteSession }[action]
      const result = await operation(id, controller.signal)
      if (generation !== generationRef.current) return false
      if (action === 'delete' && id !== sessionId) return true
      if (action === 'resume' && sessionId && id !== sessionId) {
        void resetChat(sessionId, saved?.revision).catch(() => {})
      }
      if (action === 'save') {
        setMessages(current => current.map((item, index) =>
          index === current.length - 1 && item.role === 'assistant'
            ? { ...item, expected: result.expected_answer } : item))
      } else {
        setErrorCode(null)
        setRetryDraft(null)
        setSyntheticConsent(false)
        setSessionId(result?.session_id ?? null)
        setMessages(action === 'resume' ? [{
          id: newMessageId(), role: 'assistant', language: result.preferred_language,
          expected: result.expected_answer,
          scholarship: result.public_scholarship,
          text: [...new Set([result.summary, result.question].filter(Boolean))].join(' '), isMock: true, restored: true,
        }] : [])
      }
      setSaved(action === 'delete' ? null : { revision: result.revision, expiresAt: result.expires_at })
      return true
    } finally {
      if (generation === generationRef.current) {
        processingRef.current = false
        controllerRef.current = null
        setProgressBusy(false)
      }
    }
  }, [sessionId, saved, demo])

  useEffect(() => {
    if (!pilot?.wait) return
    const timer = setInterval(checkPilot, 2000)
    return () => clearInterval(timer)
  }, [pilot?.wait, checkPilot])

  const clearError = useCallback(() => setErrorCode(null), [])
  const value = useMemo(() => ({
    pilot, hybridAvailable, syntheticConsent, setSyntheticConsent,
    messages, demo, journey,
    saved, progressBusy, changeProgress, workspaceKey,
    sessionId,
    isProcessing,
    errorCode,
    canRetry: !pilot?.voice && Boolean(retryDraft),
    sendMessage,
    retryMessage,
    restartConversation,
    clearError,
  }), [pilot, hybridAvailable, syntheticConsent, messages, demo, journey, workspaceKey, saved, progressBusy, changeProgress, sessionId, isProcessing, errorCode, retryDraft, sendMessage, retryMessage, restartConversation, clearError])

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}
