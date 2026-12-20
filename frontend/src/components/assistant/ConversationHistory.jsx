import { useEffect, useRef } from 'react'

function ConversationHistory({ messages, welcome, t }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  return (
    <section className="conversation-section" aria-labelledby="conversation-heading">
      <div className="conversation-heading-row">
        <h3 id="conversation-heading">{t.conversationTitle}</h3>
        <span className="conversation-local"><span aria-hidden="true" />{t.localMock}</span>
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
            <div className="message-content">
              <span className="message-author">{message.role === 'assistant' ? t.assistantLabel : t.youLabel}</span>
              <p>{message.text}</p>
              {message.role === 'assistant' && message.mock && <span className="message-mock-label">{message.mockLabel}</span>}
            </div>
          </article>
        ))}
        <div ref={bottomRef} />
      </div>
    </section>
  )
}

export default ConversationHistory
