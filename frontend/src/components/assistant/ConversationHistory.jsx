import ScholarshipCard from './ScholarshipCard'
import { responseSource } from '../../utils/responseSource'
import { isCurrentQuestion } from '../../utils/currentQuestion'
import { useEffect, useRef, useState } from 'react'
import { Check, Copy, Volume2 } from 'lucide-react'
import { conversationText } from '../../utils/conversationText'

function ConversationHeading({ messages, t, responseModeLabel }) {
  const [result, setResult] = useState(null)
  const manualText = useRef(null)

  useEffect(() => {
    if (result === 'manual') manualText.current?.select()
    if (result !== 'copied') return
    const timer = setTimeout(() => setResult(null), 2500)
    return () => clearTimeout(timer)
  }, [result])

  async function copyConversation() {
    try {
      await navigator.clipboard.writeText(conversationText(messages, t))
      setResult('copied')
    } catch {
      setResult('manual')
      manualText.current?.select()
    }
  }

  const Icon = result === 'copied' ? Check : Copy
  return (
    <>
      <div className="conversation-heading-row">
        <h3 id="conversation-heading">{t.conversationTitle}</h3>
        <button type="button" className="conversation-copy" onClick={copyConversation}>
          <Icon size={15} aria-hidden="true" />
          <span aria-live="polite">{result === 'copied' ? t.copied : t.copyConversation}</span>
        </button>
        <span className="conversation-local"><span aria-hidden="true" />{responseModeLabel}</span>
      </div>
      {result === 'manual' && (
        <label className="conversation-manual">
          {t.manualCopy}
          <textarea ref={manualText} readOnly rows={4} value={conversationText(messages, t)} onFocus={e => e.target.select()} />
        </label>
      )}
    </>
  )
}

function ConversationHistory({ onSeparate, separateLabel, messages, onAnswer, disabled, revision, isProcessing, t, onReplay, activeMessageId, isSpeaking, isPaused, speechT }) {
  const bottomRef = useRef(null)
  const currentCard = useRef(null)
  const follow = useRef(true)
  const latestAssistantMessage = [...messages].reverse().find((message) => message.role === 'assistant')
  const label = message => responseSource(message, t)
  const responseModeLabel = latestAssistantMessage
    ? label(latestAssistantMessage)
    : t.responseModePending

  useEffect(() => {
    const list = bottomRef.current?.parentElement
    if (list && follow.current) list.scrollTop = list.scrollHeight
  }, [messages, isProcessing])

  useEffect(() => {
    if (messages.at(-1)?.scholarship && window.matchMedia('(max-width: 600px)').matches &&
        document.activeElement?.id === 'citizen-message') {
      currentCard.current?.querySelector('h4 + p')?.scrollIntoView({ block: 'nearest' })
    }
  }, [messages])

  return (
    <section ref={currentCard} className="conversation-section" aria-labelledby="conversation-heading">
      <ConversationHeading key={messages.at(-1)?.id} messages={messages} t={t} responseModeLabel={responseModeLabel} />
      <div className="conversation-history" onScroll={({ currentTarget: list }) => {
        follow.current = list.scrollHeight - list.scrollTop - list.clientHeight < 50
      }} aria-live="polite" aria-relevant="additions text">
        <article className="message-row assistant-message">
          <span className="message-avatar assistant-avatar" aria-hidden="true">J</span>
          <div className="message-content">
            <span className="message-author">{t.assistantLabel}</span>
            <p>{t.welcome}</p>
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
              {isCurrentQuestion(messages, message, revision, isProcessing) && (
                  <div className="answer-options" role="group" aria-label={message.text}>
                    {message.expected.field === 'public_person' &&
                      <button type="button" disabled={disabled} onClick={onSeparate}>{separateLabel}</button>}
                    {message.expected.options.map(option => (
                      <button key={option.value} type="button" disabled={disabled}
                        onClick={() => onAnswer(message.expected, option)}>{option.label}</button>
                    ))}
                  </div>
                )}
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
      <ScholarshipCard data={messages.at(-1)?.scholarship} language={latestAssistantMessage?.language} />
    </section>
  )
}

export default ConversationHistory
