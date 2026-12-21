import { LoaderCircle, Mic, Square } from 'lucide-react'

function MicrophoneButton({ onClick, label, status }) {
  const Icon = status === 'recording' ? Square : status === 'requesting' || status === 'processing' ? LoaderCircle : Mic
  return (
    <button
      type="button"
      className={`microphone-button${status === 'recording' ? ' is-recording' : ''}`}
      onClick={onClick}
      aria-label={label}
      aria-pressed={status === 'recording'}
      disabled={status === 'requesting' || status === 'processing'}
    >
      <span className="microphone-inner"><Icon size={status === 'recording' ? 25 : 32} strokeWidth={1.7} aria-hidden="true" /></span>
    </button>
  )
}

export default MicrophoneButton
