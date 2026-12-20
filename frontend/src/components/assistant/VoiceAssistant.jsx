import { useState } from 'react'
import { AudioLines, RotateCcw, RotateCw } from 'lucide-react'
import AudioWaveform from './AudioWaveform'
import ConversationHistory from './ConversationHistory'
import MessageInput from './MessageInput'
import MicrophoneButton from './MicrophoneButton'
import Button from '../common/Button'
import StatusBadge from '../common/StatusBadge'
import { useChat } from '../../hooks/useChat'

function VoiceAssistant({ language, t }) {
  const [draft, setDraft] = useState('')
  const [voiceNotice, setVoiceNotice] = useState(false)
  const {
    messages,
    isProcessing,
    errorCode,
    canRetry,
    sendMessage,
    retryMessage,
    restartConversation: clearConversation,
    clearError,
  } = useChat()

  const errorMessages = {
    empty: t.emptyMessage,
    'too-long': t.tooLong,
    timeout: t.chatTimeoutError,
    network: t.chatNetworkError,
    validation: t.chatValidationError,
    server: t.chatServerError,
    'invalid-response': t.chatGenericError,
    request: t.chatGenericError,
    unknown: t.chatGenericError,
  }
  const errorText = errorMessages[errorCode] || t.chatGenericError

  function handleSubmit(event) {
    event?.preventDefault()
    if (sendMessage(draft, language)) setDraft('')
  }

  function changeDraft(nextValue) {
    setDraft(nextValue)
    if (errorCode) clearError()
  }

  function restartConversation() {
    if (messages.length && !window.confirm(t.restartConfirm)) return
    clearConversation()
    setDraft('')
    clearError()
    setVoiceNotice(false)
  }

  return (
    <section className="panel assistant-panel" aria-labelledby="voice-title">
      <div className="assistant-topline">
        <StatusBadge tone="teal" dot>{t.prototype}</StatusBadge>
        <Button className="restart-button" icon={RotateCcw} onClick={restartConversation}>{t.restart}</Button>
      </div>
      <div className="voice-welcome">
        <div className="voice-icon" aria-hidden="true"><AudioLines size={22} /></div>
        <h2 id="voice-title">{t.voiceTitle}</h2>
        <p>{t.voiceHint}</p>
      </div>
      <div className="voice-control">
        <div className="microphone-wrap">
          <MicrophoneButton label={t.micLabel} onClick={() => setVoiceNotice(true)} />
          <span className="mic-corner mic-corner-one" aria-hidden="true" />
          <span className="mic-corner mic-corner-two" aria-hidden="true" />
        </div>
        <AudioWaveform />
        <span className="voice-status"><span className="voice-status-dot" aria-hidden="true" />{t.voicePendingLabel}</span>
        {voiceNotice && <p className="voice-notice" role="status">{t.micPending}</p>}
      </div>
      <ConversationHistory messages={messages} welcome={t.welcome} isProcessing={isProcessing} t={t} />
      {errorCode && errorCode !== 'empty' && errorCode !== 'too-long' && (
        <div className="chat-error" role="alert">
          <span>{errorText}</span>
          {canRetry && (
            <Button className="retry-button" icon={RotateCw} onClick={retryMessage} disabled={isProcessing}>
              {t.retryMessage}
            </Button>
          )}
        </div>
      )}
      <MessageInput
        value={draft}
        onChange={changeDraft}
        onSubmit={handleSubmit}
        error={errorCode === 'empty' || errorCode === 'too-long' ? errorText : ''}
        isProcessing={isProcessing}
        t={t}
      />
    </section>
  )
}

export default VoiceAssistant
