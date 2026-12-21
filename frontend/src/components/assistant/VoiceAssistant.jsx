import { useEffect, useRef, useState } from 'react'
import { AudioLines, RotateCcw, RotateCw, X } from 'lucide-react'
import AudioWaveform from './AudioWaveform'
import ConversationHistory from './ConversationHistory'
import MessageInput from './MessageInput'
import MicrophoneButton from './MicrophoneButton'
import Button from '../common/Button'
import StatusBadge from '../common/StatusBadge'
import { useChat } from '../../hooks/useChat'
import { useVoiceRecorder } from '../../hooks/useVoiceRecorder'
import { voiceTranslations } from '../../i18n/translations'

function formatDuration(totalSeconds) {
  return `00:${String(totalSeconds).padStart(2, '0')}`
}

function VoiceAssistant({ language, t }) {
  const [draft, setDraft] = useState('')
  const [pendingTranscript, setPendingTranscript] = useState(null)
  const draftRef = useRef('')
  const voice = useVoiceRecorder()
  const voiceT = voiceTranslations[language] || voiceTranslations.en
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

  useEffect(() => {
    if (!voice.transcript) return
    if (draftRef.current.trim()) {
      setPendingTranscript(voice.transcript)
    } else {
      draftRef.current = voice.transcript
      setDraft(voice.transcript)
    }
  }, [voice.transcript])

  function handleSubmit(event) {
    event?.preventDefault()
    if (sendMessage(draft, language)) {
      draftRef.current = ''
      setDraft('')
      setPendingTranscript(null)
      voice.clearTranscript()
    }
  }

  function changeDraft(nextValue) {
    draftRef.current = nextValue
    setDraft(nextValue)
    if (!nextValue) {
      setPendingTranscript(null)
      if (voice.transcript) voice.clearTranscript()
    }
    if (errorCode) clearError()
  }

  function restartConversation() {
    if (messages.length && !window.confirm(t.restartConfirm)) return
    clearConversation()
    voice.cancelRecording()
    draftRef.current = ''
    setDraft('')
    setPendingTranscript(null)
    clearError()
  }

  function usePendingTranscript() {
    if (!pendingTranscript) return
    draftRef.current = pendingTranscript
    setDraft(pendingTranscript)
    setPendingTranscript(null)
    voice.clearTranscript()
  }

  function keepCurrentDraft() {
    setPendingTranscript(null)
    voice.clearTranscript()
  }

  function clearVoiceDraft() {
    draftRef.current = ''
    setDraft('')
    setPendingTranscript(null)
    voice.clearTranscript()
  }

  const statusText = voice.status === 'requesting'
    ? voiceT.requesting
    : voice.status === 'recording'
      ? `${voiceT.listening} ${formatDuration(voice.durationSeconds)}`
      : voice.status === 'processing'
        ? voiceT.transcribing
        : voice.status === 'transcribed'
          ? voiceT.review
          : voice.status === 'error'
            ? voiceT[voice.errorCode] || voiceT.generic
            : voiceT.tapToSpeak
  const microphoneLabel = voice.status === 'recording'
    ? voiceT.stopRecording
    : voice.status === 'requesting'
      ? voiceT.requesting
      : voice.status === 'processing'
        ? voiceT.transcribing
        : voice.status === 'error'
          ? voiceT.retry
          : voiceT.tapToSpeak

  return (
    <section className="panel assistant-panel" aria-labelledby="voice-title">
      <div className="assistant-topline">
        <StatusBadge tone="teal" dot>{t.prototype}</StatusBadge>
        <Button className="restart-button" icon={RotateCcw} onClick={restartConversation}>{t.restart}</Button>
      </div>
      <div className="voice-welcome">
        <div className="voice-icon" aria-hidden="true"><AudioLines size={22} /></div>
        <h2 id="voice-title">{t.voiceTitle}</h2>
        <p>{voiceT.hint}</p>
      </div>
      <div className="voice-control">
        <div className="microphone-wrap">
          <MicrophoneButton
            label={microphoneLabel}
            status={voice.status === 'error' ? 'idle' : voice.status}
            onClick={() => voice.status === 'recording' ? voice.stopRecording() : void voice.startRecording(language)}
          />
          <span className="mic-corner mic-corner-one" aria-hidden="true" />
          <span className="mic-corner mic-corner-two" aria-hidden="true" />
        </div>
        <AudioWaveform active={voice.status === 'recording'} level={voice.level} />
        <span className={`voice-status voice-status--${voice.status}`} role="status" aria-live="polite">
          <span className="voice-status-dot" aria-hidden="true" />{statusText}
        </span>
        {(voice.status === 'recording' || voice.status === 'requesting' || voice.status === 'processing') && (
          <Button className="voice-cancel-button" icon={X} onClick={voice.cancelRecording}>{voiceT.cancel}</Button>
        )}
        {pendingTranscript && (
          <div className="voice-notice" role="status">
            <p>{voiceT.pendingTranscript}</p>
            <blockquote>{pendingTranscript}</blockquote>
            <div className="transcript-actions">
              <Button onClick={usePendingTranscript}>{voiceT.useTranscript}</Button>
              <Button onClick={keepCurrentDraft}>{voiceT.keepDraft}</Button>
            </div>
          </div>
        )}
        {voice.status === 'transcribed' && !pendingTranscript && (
          <Button className="voice-retry-button" onClick={clearVoiceDraft}>{voiceT.clearTranscript}</Button>
        )}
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
