import { apiClient } from '../../services/api'
import { useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import { AudioLines, Pause, Play, RotateCcw, RotateCw, Settings2, Square, Volume2, X } from 'lucide-react'
import { RecognitionSettings, RecognitionReview } from './RecognitionSettings'
import SavedSessionsPanel from './SavedSessionsPanel'
import { progressTranslations } from '../../i18n/progress'
import AudioWaveform from './AudioWaveform'
import ConversationHistory from './ConversationHistory'
import MessageInput from './MessageInput'
import MicrophoneButton from './MicrophoneButton'
import Button from '../common/Button'
import StatusBadge from '../common/StatusBadge'
import { useChat } from '../../hooks/useChat'
import { appendTranscript, displayTranscript, transcriptTarget } from '../../utils/recognition'
import { useVoiceRecorder } from '../../hooks/useVoiceRecorder'
import { speechTranslations, voiceTranslations } from '../../i18n/translations'
import { useSpeechSynthesis } from '../../hooks/useSpeechSynthesis'

function formatDuration(totalSeconds) {
  return `00:${String(totalSeconds).padStart(2, '0')}`
}

function VoiceAssistant({ language, t, settings }) {
  const replyLanguage = settings.reply === 'follow' ? language : settings.reply
  const [draft, setDraft] = useState('')
  const [pendingTranscript, setPendingTranscript] = useState(null)
  const [undoDraft, setUndoDraft] = useState(null)
  const append = pendingTranscript && appendTranscript(draft, pendingTranscript)
  const [showSpeechSettings, setShowSpeechSettings] = useState(false)
  const {
    pilot, hybridAvailable, syntheticConsent, setSyntheticConsent,
    messages, saved, progressBusy, sessionId, demo,
    isProcessing,
    errorCode,
    canRetry,
    sendMessage,
    retryMessage,
    restartConversation: clearConversation,
    clearError,
  } = useChat()
  const draftRef = useRef('')
  const seenAssistantMessagesRef = useRef(new Set(messages.filter((message) => message.role === 'assistant').map((message) => message.id)))
  const pendingAutoSpeechRef = useRef(null)
  const previousLanguageRef = useRef(language)
  const navigate = useNavigate()
  const lastSeen = useRef(messages.at(-1)?.id)
  useEffect(() => {
    const latest = messages.at(-1)
    if (latest?.prepared && latest.id !== lastSeen.current) navigate('/report')
    lastSeen.current = latest?.id
  }, [messages, navigate])
  const expectedKind = messages.at(-1)?.expected?.kind
  const voice = useVoiceRecorder(['student_status', 'status_confirmation', 'document_availability', 'confirmation'].includes(expectedKind))
  const busy = ['requesting', 'recording', 'processing'].includes(voice.status)
  const speech = useSpeechSynthesis()
  const stopSpeech = speech.stop
  const speakSpeech = speech.speak
  const autoSpeak = speech.autoSpeak
  const voiceT = voiceTranslations[language] || voiceTranslations.en
  const speechT = speechTranslations[language] || speechTranslations.en

  const progress = progressTranslations[language]
  const errorMessages = {
    expired: progress.expired, stale: progress.stale,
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

  const previousTranscript = useRef(null)
  const edited = useRef(false)
  useEffect(() => {
    const fresh = previousTranscript.current !== voice.transcript
    previousTranscript.current = voice.transcript
    if (!voice.transcript) return
    const target = transcriptTarget({ fresh, edited: edited.current,
      hasDraft: Boolean(draftRef.current.trim()), pending: Boolean(pendingTranscript) })
    if (target === 'preserve') return
    const visible = displayTranscript(voice.transcript, voice.roman, settings.display)
    if (target === 'pending') {
      setPendingTranscript(visible)
    } else {
      edited.current = false
      draftRef.current = visible
      setDraft(visible)
    }
  }, [voice.transcript, voice.roman, settings.display, pendingTranscript])

  useEffect(() => {
    if (previousLanguageRef.current !== language) {
      stopSpeech()
      pendingAutoSpeechRef.current = null
      previousLanguageRef.current = language
    }
  }, [language, stopSpeech])

  useEffect(() => {
    for (const message of messages) {
      if (message.role !== 'assistant' || seenAssistantMessagesRef.current.has(message.id)) continue
      seenAssistantMessagesRef.current.add(message.id)
      if (message.restored) continue
      if (autoSpeak && !['requesting', 'recording', 'processing'].includes(voice.status)) {
        if (speech.availableVoices.length) speakSpeech(message.text, message.language || language, { messageId: message.id })
        else pendingAutoSpeechRef.current = message
      }
    }
  }, [messages, language, autoSpeak, speakSpeech, speech.availableVoices, voice.status])

  useEffect(() => {
    if (!autoSpeak) {
      pendingAutoSpeechRef.current = null
      return
    }
    const message = pendingAutoSpeechRef.current
    if (!message || !speech.availableVoices.length) return
    pendingAutoSpeechRef.current = null
    if (!['requesting', 'recording', 'processing'].includes(voice.status)) {
      speakSpeech(message.text, message.language || language, { messageId: message.id })
    }
  }, [autoSpeak, language, speakSpeech, speech.availableVoices, voice.status])

  function chooseAnswer(question, option) {
    if (busy || isProcessing || progressBusy || messages.at(-1)?.expected !== question) return
    if (option.value === 'type_marks') {
      document.getElementById('citizen-message')?.focus()
      return
    }
    if (sendMessage(option.label, replyLanguage, { question_id: question.question_id, value: option.value })) {
      stopSpeech()
      pendingAutoSpeechRef.current = null
      voice.clearTranscript()
      setPendingTranscript(null)
    }
  }

  const [reviewed, setReviewed] = useState(null)
  const [approvalNotice, setApprovalNotice] = useState('')
  const approving = useRef(false)
  const voiceMode = pilot?.voice && syntheticConsent
  const reviewKey = JSON.stringify([draft, sessionId, saved?.revision, replyLanguage, messages.length])
  const reviewRef = useRef(null)

  useEffect(() => {
    reviewRef.current = voiceMode ? reviewKey : null
    return () => { reviewRef.current = null }
  }, [voiceMode, reviewKey])

  function clearReview() {
    setReviewed(null)
    setApprovalNotice('')
    if (pilot?.voice && approving.current) {
      reviewRef.current = null
      void apiClient.delete('/api/v1/voice-approval').catch(() => {})
    }
  }

  async function handleSubmit(event, local = false) {
    event?.preventDefault()
    if (approving.current || isProcessing) return
    let approval
    if (voiceMode && !local) {
      if (reviewed !== reviewKey || busy || pendingTranscript || pilot.wait) {
        setApprovalNotice('Review the current draft and wait for Groq, or use Send locally.')
        return
      }
      approving.current = true
      try {
        const { data } = await apiClient.post('/api/v1/voice-approval', {
          message: draft, language: replyLanguage, synthetic_only: true,
          session_id: sessionId, revision: saved?.revision,
        })
        if (reviewRef.current !== reviewKey || !data.approval) {
          void apiClient.delete('/api/v1/voice-approval').catch(() => {})
          return
        }
        approval = data.approval
      } catch {
        setApprovalNotice('No external request. Check for private details, unsupported wording or a cooldown. Edit or send locally.')
        return
      } finally {
        approving.current = false
        setReviewed(null)
      }
    }
    if (sendMessage(draft, replyLanguage, undefined, approval)) {
      clearReview()
      stopSpeech()
      pendingAutoSpeechRef.current = null
      setUndoDraft(null)
      if (busy) voice.cancelRecording()
      draftRef.current = ''
      setDraft('')
      setPendingTranscript(null)
      voice.clearTranscript()
    }
  }

  function changeDraft(nextValue) {
    clearReview()
    setUndoDraft(null)
    edited.current = true
    draftRef.current = nextValue
    setDraft(nextValue)
    if (!nextValue) {
      setPendingTranscript(null)
      if (voice.transcript) voice.clearTranscript()
    }
    if (errorCode) clearError()
  }

  function restartConversation() {
    clearReview()
    if (messages.length && !window.confirm(saved ? progress.keep : progress.clear)) return
    clearConversation()
    clearWorkspace()
  }

  function clearWorkspace() {
    speech.stop()
    speech.clearReplayTarget()
    pendingAutoSpeechRef.current = null
    voice.cancelRecording()
    setUndoDraft(null)
    draftRef.current = ''
    setDraft('')
    setPendingTranscript(null)
    clearError()
  }

  function usePendingTranscript() {
    if (!pendingTranscript) return
    setUndoDraft(null)
    edited.current = false
    draftRef.current = pendingTranscript
    setDraft(pendingTranscript)
    setPendingTranscript(null)
  }

  function keepCurrentDraft() {
    setPendingTranscript(null)
    voice.clearTranscript()
  }

  function appendPending() {
    if (!append?.value || draftRef.current !== draft) return
    changeDraft(append.value)
    setUndoDraft(draft)
    setPendingTranscript(null)
  }

  function clearVoiceDraft() {
    setUndoDraft(null)
    draftRef.current = ''
    setDraft('')
    setPendingTranscript(null)
    voice.clearTranscript()
  }

  function replayMessage(message) {
    speech.speak(message.text, message.language || language, { messageId: message.id })
  }

  const speechStatus = speech.isPaused
    ? speechT.paused
    : speech.isSpeaking
      ? speechT.speaking
      : speech.error
        ? speechT[speech.error] || speechT.playbackFailed
        : !speech.isSupported
          ? speechT.unsupported
          : speech.availableVoices.length ? speechT.idle : speechT.speechUnavailable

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
        <Button className="restart-button" icon={RotateCcw} onClick={restartConversation} disabled={progressBusy}>{t.demoRestart || progress.start}</Button>
      </div>
      {!demo && <SavedSessionsPanel key={sessionId || "new"} language={language} onSwitch={clearWorkspace} />}
      <div className="voice-welcome">
        <div className="voice-icon" aria-hidden="true"><AudioLines size={22} /></div>
        <h2 id="voice-title">{t.voiceTitle}</h2>
        <p>{voiceT.hint}</p>
      </div>
      {!demo && (
        <div className="pilot-status" role="status">
          {hybridAvailable
            ? `Groq synthetic pilot · ${pilot.remaining} remaining · ${syntheticConsent ? 'Opted in' : 'Local until selected'}`
            : 'Groq off · Local processing'}
        </div>
      )}
      {hybridAvailable && !demo && (
        <>
          {pilot.example && (
            <button type="button" className="pilot-example"
              disabled={busy || isProcessing || !!draft || !!pendingTranscript || !!sessionId}
              onClick={() => changeDraft(pilot.example)}>
              Insert approved Hinglish example for review
            </button>
          )}
          <label className="synthetic-consent">
            <input type="checkbox" disabled={busy || isProcessing} checked={syntheticConsent}
              onChange={event => { clearReview(); setSyntheticConsent(event.target.checked) }} />
            {pilot.voice ? 'Supervised Groq voice (synthetic test) · ' + pilot.model + ' · Local audio recognition. Only approved fictional text goes to Groq. Keep real details local.' : language === 'hi'
              ? 'केवल इस सत्र में स्वीकृत काल्पनिक संदेश Groq को समझने के लिए भेजें। निजी जानकारी न दें। स्थानीय मोड के लिए हटाएँ।'
              : language === 'hinglish'
                ? 'Sirf is session ke manzoor kiye gaye kalpanik messages Groq ko samajhne ke liye bhejein. Niji jaankari na dein. Local ke liye tick hataayein.'
                : 'Send approved synthetic text to Groq for interpretation this session. No real personal data. Uncheck for local processing.'}
          </label>
        </>
      )}
      <RecognitionSettings settings={settings} language={language} busy={busy} />
      <div className="voice-control">
        <div className="microphone-wrap">
          <MicrophoneButton
            label={microphoneLabel}
            status={voice.status === 'error' ? 'idle' : voice.status}
            onClick={() => {
              if (voice.status === 'recording') voice.stopRecording()
              else {
                speech.stop()
                setPendingTranscript(null)
                void voice.startRecording(settings.mic)
              }
            }}
          />
          <span className="mic-corner mic-corner-one" aria-hidden="true" />
          <span className="mic-corner mic-corner-two" aria-hidden="true" />
        </div>
        <AudioWaveform active={voice.status === 'recording'} level={voice.level} />
        <span className={`voice-status voice-status--${voice.status}`} role="status" aria-live="polite">
          <span className="voice-status-dot" aria-hidden="true" />{statusText}
        </span>
        <RecognitionReview display={settings.display} language={language} voice={voice} pending={pendingTranscript} />
        {voice.canRetryEnglish && !pendingTranscript && (
          <button type="button" className="speech-settings-button english-retry"
            onClick={() => voice.retryHindi('english')}>{voiceT.englishRetry}</button>
        )}
        {busy && (
          <Button className="voice-cancel-button" icon={X} onClick={voice.cancelRecording}>{voiceT.cancel}</Button>
        )}
        {pendingTranscript && (
          <div className="voice-notice" role="status">
            <p>{voice.alternative ? voiceT.compare : voiceT.pendingTranscript}</p>
            <blockquote>{pendingTranscript}</blockquote>
            <div className="transcript-actions">
              <Button onClick={usePendingTranscript}>{voiceT.useTranscript}</Button>
              {!voice.alternative && <Button onClick={appendPending} disabled={!!append.error}>{voiceT.append}</Button>}
              <Button onClick={keepCurrentDraft}>{voiceT.keepDraft}</Button>
            </div>
            {!voice.alternative && append.error && <p>{append.error === 'duplicate' ? voiceT.duplicate : t.tooLong}</p>}
          </div>
        )}
        {undoDraft !== null && !busy && !pendingTranscript && (
          <Button icon={RotateCcw} onClick={() => { changeDraft(undoDraft); voice.clearTranscript() }}>{voiceT.undo}</Button>
        )}
        {voice.status === 'transcribed' && !pendingTranscript && (
          <Button className="voice-retry-button" onClick={clearVoiceDraft}>{voiceT.clearTranscript}</Button>
        )}
      </div>
      <div className="speech-toolbar">
        <label className="speech-auto-toggle">
          <input type="checkbox" checked={speech.autoSpeak} onChange={(event) => speech.setAutoSpeak(event.target.checked)} disabled={!speech.isSupported} />
          <Volume2 size={15} aria-hidden="true" />
          <span>{speechT.automatic}</span>
        </label>
        <button type="button" className="speech-settings-button" onClick={() => setShowSpeechSettings((open) => !open)} aria-expanded={showSpeechSettings} aria-controls="speech-settings">
          <Settings2 size={15} aria-hidden="true" />{speechT.settings}
        </button>
      </div>
      {showSpeechSettings && (
        <section id="speech-settings" className="speech-settings" aria-label={speechT.settings}>
          <label>
            <span>{speechT.speed}</span>
            <select value={speech.speechRate} onChange={(event) => speech.setSpeechRate(event.target.value)}>
              {[0.75, 0.9, 1, 1.1, 1.25].map((rate) => <option key={rate} value={rate}>{rate === 1 ? '1.0' : rate}x</option>)}
            </select>
          </label>
          <label>
            <span>{speechT.voice}</span>
            <select value={speech.selectedVoiceURI} onChange={(event) => speech.selectVoice(event.target.value)} disabled={!speech.isSupported || speech.availableVoices.length === 0}>
              <option value="">{speechT.defaultVoice}</option>
              {speech.availableVoices.map((item) => <option key={item.voiceURI} value={item.voiceURI}>
                {item.name} · {item.lang} · {item.localService === true ? speechT.localVoice : speechT.remoteVoice}{item.default ? ' · default' : ''}
              </option>)}
            </select>
          </label>
          <label className="speech-volume-control">
            <span>{speechT.volume}</span>
            <input type="range" min="0" max="1" step="0.1" value={speech.volume} onChange={(event) => speech.setSpeechVolume(event.target.value)} />
          </label>
          <label className="speech-remote-toggle">
            <input type="checkbox" checked={speech.allowRemoteVoices} onChange={(event) => speech.setAllowRemoteVoices(event.target.checked)} />
            <span>{speechT.allowRemote}</span>
          </label>
          <p className="speech-privacy-note">{speechT.remoteNotice}</p>
          {speech.availableVoices.length === 0 && speech.isSupported && <p className="speech-privacy-note">{speechT.voicesEmpty}</p>}
        </section>
      )}
      <div className={`speech-status${speech.isSpeaking && !speech.isPaused ? ' is-speaking' : ''}`} role="status" aria-live="polite">
        <span className="speech-status-dot" aria-hidden="true" />{speechStatus}
        {speech.isSpeaking && (
          <div className="speech-playback-controls">
            <button type="button" onClick={speech.isPaused ? speech.resume : speech.pause} aria-label={speech.isPaused ? speechT.resume : speechT.pause}>
              {speech.isPaused ? <Play size={14} aria-hidden="true" /> : <Pause size={14} aria-hidden="true" />}
            </button>
            <button type="button" onClick={speech.repeat} aria-label={speechT.repeat}><RotateCcw size={14} aria-hidden="true" /></button>
            <button type="button" onClick={speech.stop} aria-label={speechT.stop}><Square size={13} aria-hidden="true" /></button>
          </div>
        )}
      </div>
      <ConversationHistory
        onSeparate={restartConversation}
        separateLabel={progress.start}
        messages={messages}
        onAnswer={chooseAnswer}
        disabled={busy || progressBusy}
        revision={saved?.revision ?? null}
        isProcessing={isProcessing}
        t={t}
        onReplay={replayMessage}
        activeMessageId={speech.activeMessageId}
        isSpeaking={speech.isSpeaking}
        isPaused={speech.isPaused}
        speechT={speechT}
      />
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
      {voiceMode && (
        <div className="voice-approval">
          <label className="synthetic-consent">
            <input type="checkbox" disabled={!draft.trim() || busy || !!pendingTranscript || isProcessing}
              checked={reviewed === reviewKey} onChange={event => setReviewed(event.target.checked ? reviewKey : null)} />
            I reviewed the exact text below. It is fictional, contains no personal data and I approve one Groq request on Send.
          </label>
          {pilot.wait > 0 && <p role="status">Groq available in about {pilot.wait}s. Your draft stays here.</p>}
          <button className="pilot-example send-local" type="button" disabled={busy || isProcessing}
            onClick={event => handleSubmit(event, true)}>Send locally · confirmations and follow-ups</button>
          {approvalNotice && <p role="alert">{approvalNotice}</p>}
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
