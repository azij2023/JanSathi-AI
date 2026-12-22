import { useEffect, useRef } from 'react'
import { Volume2 } from 'lucide-react'

function ConversationHistory({ messages, welcome, isProcessing, t, onReplay, activeMessageId, isSpeaking, isPaused, speechT }) {
  const bottomRef = useRef(null)
  const latestAssistantMessage = [...messages].reverse().find((message) => message.role === 'assistant')
  const label = message => t.routes?.[message.route] ?? (message.isMock ? t.backendMockLabel : t.liveAiLabel)
  const responseModeLabel = latestAssistantMessage
    ? label(latestAssistantMessage)
    : t.responseModePending

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, isProcessing])

  return (
    <section className="conversation-section" aria-labelledby="conversation-heading">
      <div className="conversation-heading-row">
        <h3 id="conversation-heading">{t.conversationTitle}</h3>
        <span className="conversation-local"><span aria-hidden="true" />{responseModeLabel}</span>
      </div>
      <div className="conversation-history" aria-live="polite" aria-relevant="additions text">
        <article className="message-row assistant-message">
          <span className="message-avatar assistant-avatar" aria-hidden="true">J</span>
          <div className="message-content">
            <span className="message-author">{t.assistantLabel}</span>
            <p>{welcome}</p>
          </div>
        </article>
        {messages.map((message) => (
          <article className={`message-row ${message.role}-message`} key={message.id}>
            <span className={`message-avatar ${message.role === 'assistant' ? 'assistant-avatar' : 'citizen-avatar'}`} aria-hidden="true">
              {message.role === 'assistant' ? 'J' : 'Y'}
            </span>
            <div className={`message-content${message.id === activeMessageId && isSpeaking ? ' message-speaking' : ''}`}>
              <span className="message-author">{message.role === 'assistant' ? t.assistantLabel : t.youLabel}</span>
              <p>{message.text}</p>
              {message.role === 'citizen' && message.delivery === 'failed' && (
                <span className="message-delivery-error">{t.messageFailed}</span>
              )}
              {message.role === 'citizen' && message.delivery === 'pending' && (
                <span className="message-delivery-pending">{t.sending}</span>
              )}
              {message.role === 'assistant' && (
                <div className="assistant-message-footer">
                  <span className="message-mock-label">{label(message)}</span>
                  <button
                    type="button"
                    className="speech-replay-button"
                    onClick={() => onReplay(message)}
                    aria-label={`${speechT.repeat}: ${message.text}`}
                    aria-pressed={message.id === activeMessageId && isSpeaking}
                    title={speechT.repeat}
                  >
                    <Volume2 size={15} aria-hidden="true" />
                    <span>{message.id === activeMessageId && isPaused ? speechT.paused : speechT.repeat}</span>
                  </button>
                </div>
              )}
            </div>
          </article>
        ))}
        {isProcessing && (
          <div className="assistant-processing" role="status">
            <span className="processing-dot" aria-hidden="true" />{t.processingMessage}
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </section>
  )
}

export default ConversationHistory
