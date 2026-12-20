import { useState } from 'react'
import { AudioLines, RotateCcw } from 'lucide-react'
import AudioWaveform from './AudioWaveform'
import ConversationHistory from './ConversationHistory'
import MessageInput from './MessageInput'
import MicrophoneButton from './MicrophoneButton'
import Button from '../common/Button'
import StatusBadge from '../common/StatusBadge'

function VoiceAssistant({ t }) {
  const [messages, setMessages] = useState([])
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [voiceNotice, setVoiceNotice] = useState(false)

  function sendMessage(event) {
    event?.preventDefault()
    if (!draft.trim()) {
      setError(t.emptyMessage)
      return
    }
    if (draft.length > 2000) {
      setError(t.tooLong)
      return
    }
    const submitted = draft
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: 'citizen', text: submitted },
      { id: crypto.randomUUID(), role: 'assistant', text: t.mockReply, mock: true, mockLabel: t.localMock },
    ])
    setDraft('')
    setError('')
  }

  function changeDraft(nextValue) {
    setDraft(nextValue)
    if (error) setError('')
  }

  function restartConversation() {
    if (messages.length && !window.confirm(t.restartConfirm)) return
    setMessages([])
    setDraft('')
    setError('')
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
      <ConversationHistory messages={messages} welcome={t.welcome} t={t} />
      <MessageInput value={draft} onChange={changeDraft} onSubmit={sendMessage} error={error} t={t} />
    </section>
  )
}

export default VoiceAssistant
