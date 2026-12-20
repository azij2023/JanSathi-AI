import { Send } from 'lucide-react'
import Button from '../common/Button'

function MessageInput({ value, onChange, onSubmit, error, isProcessing, t }) {
  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      onSubmit(event)
    }
  }

  return (
    <form className="message-form" onSubmit={onSubmit}>
      <label className="sr-only" htmlFor="citizen-message">{t.messagePlaceholder}</label>
      <textarea
        id="citizen-message"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={t.messagePlaceholder}
        maxLength={2000}
        rows={2}
        aria-describedby={error ? 'message-error message-help' : 'message-help'}
      />
      <div className="message-form-footer">
        <div id="message-help" className="input-hints"><span>{t.enterHint}</span><span>{t.shiftEnterHint}</span></div>
        <div className="send-controls">
          <span className="character-count" aria-live="polite">{value.length}/2000 {t.characterCount}</span>
          <Button type="submit" className="send-button" icon={Send} aria-label={t.send} disabled={isProcessing}>
            {isProcessing ? t.sending : t.send}
          </Button>
        </div>
      </div>
      {error && <p className="form-error" id="message-error" role="alert">{error}</p>}
    </form>
  )
}

export default MessageInput
