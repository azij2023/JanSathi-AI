import { useCallback, useMemo, useRef, useState } from 'react'
import { ChatContext } from './useChat'
import { sendChatMessage, resetChat } from '../services/api'

function newMessageId() {
  return crypto.randomUUID()
}

export function ChatProvider({ children }) {
  const [messages, setMessages] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [errorCode, setErrorCode] = useState(null)
  const [retryDraft, setRetryDraft] = useState(null)
  const controllerRef = useRef(null)
  const generationRef = useRef(0)
  const processingRef = useRef(false)

  const runRequest = useCallback(async ({ message, language, citizenMessageId }) => {
    const generation = generationRef.current
    const controller = new AbortController()
    controllerRef.current = controller
    processingRef.current = true
    setIsProcessing(true)
    setErrorCode(null)

    try {
      const response = await sendChatMessage({
        message,
        language,
        session_id: sessionId,
      }, { signal: controller.signal })

      if (generation !== generationRef.current) return

      setSessionId(response.session_id)
      setMessages((current) => [
        ...current.map((item) => (
          item.id === citizenMessageId ? { ...item, delivery: 'sent' } : item
        )),
        {
          id: newMessageId(),
          role: 'assistant',
          text: response.response,
          isMock: response.is_mock,
          language: response.language,
        },
      ])
      setRetryDraft(null)
    } catch (error) {
      if (generation !== generationRef.current || error.kind === 'cancelled') return
      setMessages((current) => current.map((item) => (
        item.id === citizenMessageId ? { ...item, delivery: 'failed' } : item
      )))
      setRetryDraft({ id: citizenMessageId, message, language })
      setErrorCode(error.kind || 'unknown')
    } finally {
      if (generation === generationRef.current) {
        processingRef.current = false
        setIsProcessing(false)
        controllerRef.current = null
      }
    }
  }, [sessionId])

  const sendMessage = useCallback((message, language) => {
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
    setRetryDraft({ id: citizenMessageId, message, language })
    void runRequest({ message, language, citizenMessageId })
    return true
  }, [runRequest])

  const retryMessage = useCallback(() => {
    if (!retryDraft || processingRef.current) return false
    void runRequest({
      message: retryDraft.message,
      language: retryDraft.language,
      citizenMessageId: retryDraft.id,
    })
    return true
  }, [retryDraft, runRequest])

  const restartConversation = useCallback(() => {
    generationRef.current += 1
    controllerRef.current?.abort()
    void resetChat(sessionId).catch(() => {
      // The old binding is already invalid locally; offline sessions expire server-side.
    })
    controllerRef.current = null
    processingRef.current = false
    setIsProcessing(false)
    setMessages([])
    setSessionId(null)
    setRetryDraft(null)
    setErrorCode(null)
  }, [sessionId])

  const clearError = useCallback(() => setErrorCode(null), [])
  const value = useMemo(() => ({
    messages,
    sessionId,
    isProcessing,
    errorCode,
    canRetry: Boolean(retryDraft),
    sendMessage,
    retryMessage,
    restartConversation,
    clearError,
  }), [messages, sessionId, isProcessing, errorCode, retryDraft, sendMessage, retryMessage, restartConversation, clearError])

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}
