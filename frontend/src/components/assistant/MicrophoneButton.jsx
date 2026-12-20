import { Mic } from 'lucide-react'

function MicrophoneButton({ onClick, label }) {
  return (
    <button type="button" className="microphone-button" onClick={onClick} aria-label={label}>
      <span className="microphone-inner"><Mic size={32} strokeWidth={1.7} aria-hidden="true" /></span>
    </button>
  )
}

export default MicrophoneButton
