import { useCallback, useEffect, useRef, useState } from 'react'
import { selectSpeechVoice } from '../utils/speechLanguage'
import { formatSpeechText } from '../utils/speechFormatter'

function readVoices(synthesis) {
  try {
    return synthesis?.getVoices?.() || []
  } catch {
    return []
  }
}

function speechErrorKey(reason) {
  return {
    'voice-unavailable': 'voiceUnavailable',
    'remote-consent-required': 'remoteConsentRequired',
    'voice-language-mismatch': 'voiceLanguageMismatch',
  }[reason] || reason
}

export function useSpeechSynthesis() {
  const [availableVoices, setAvailableVoices] = useState(() => {
    const synthesis = typeof window !== 'undefined' ? window.speechSynthesis : null
    return readVoices(synthesis)
  })
  const [selectedVoiceURI, setSelectedVoiceURI] = useState('')
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [isPaused, setIsPaused] = useState(false)
  const [activeMessageId, setActiveMessageId] = useState(null)
  const [speechRate, setSpeechRateState] = useState(1)
  const [volume, setVolumeState] = useState(1)
  const [autoSpeak, setAutoSpeakState] = useState(false)
  const [allowRemoteVoices, setAllowRemoteVoices] = useState(false)
  const [error, setError] = useState(null)
  const generationRef = useRef(0)
  const currentUtteranceRef = useRef(null)
  const repeatTargetRef = useRef(null)
  const mountedRef = useRef(false)
  const isSupported = typeof window !== 'undefined'
    && Boolean(window.speechSynthesis && typeof window.speechSynthesis.speak === 'function' && typeof SpeechSynthesisUtterance === 'function')

  const selectedVoice = availableVoices.find((voice) => voice.voiceURI === selectedVoiceURI) || null

  useEffect(() => {
    mountedRef.current = true
    const synthesis = typeof window !== 'undefined' ? window.speechSynthesis : null
    if (!isSupported) return () => { mountedRef.current = false }

    const updateVoices = () => setAvailableVoices(readVoices(synthesis))
    synthesis.addEventListener?.('voiceschanged', updateVoices)
    const voiceCheckTimer = window.setTimeout(updateVoices, 0)
    return () => {
      mountedRef.current = false
      synthesis.removeEventListener?.('voiceschanged', updateVoices)
      window.clearTimeout(voiceCheckTimer)
      generationRef.current += 1
      currentUtteranceRef.current = null
      try { synthesis.cancel() } catch { /* browser is already shutting down */ }
    }
  }, [isSupported])

  const stop = useCallback(() => {
    generationRef.current += 1
    currentUtteranceRef.current = null
    try { window.speechSynthesis?.cancel() } catch { /* unsupported browser or shutdown */ }
    setIsSpeaking(false)
    setIsPaused(false)
    setActiveMessageId(null)
  }, [])

  const speak = useCallback((text, language = 'en', options = {}) => {
    const synthesis = typeof window !== 'undefined' ? window.speechSynthesis : null
    if (!synthesis || typeof SpeechSynthesisUtterance !== 'function') {
      setError('unsupported')
      return false
    }
    const speechText = formatSpeechText(text, language)
    if (!speechText) return false

    const choice = selectSpeechVoice(availableVoices, language, speechText, {
      voiceURI: selectedVoiceURI,
      allowRemote: allowRemoteVoices,
    })
    if (!choice.voice) {
      setError(speechErrorKey(choice.reason || 'voice-unavailable'))
      return false
    }

    stop()
    const generation = generationRef.current
    const utterance = new SpeechSynthesisUtterance(speechText)
    utterance.lang = choice.targetLocale
    utterance.voice = choice.voice
    utterance.rate = speechRate
    utterance.volume = volume
    currentUtteranceRef.current = utterance
    repeatTargetRef.current = { text, language }
    setError(null)
    setIsSpeaking(true)
    setIsPaused(false)
    setActiveMessageId(options.messageId || null)
    utterance.onend = () => {
      if (generation !== generationRef.current || !mountedRef.current) return
      currentUtteranceRef.current = null
      setIsSpeaking(false)
      setIsPaused(false)
      setActiveMessageId(null)
    }
    utterance.onerror = (event) => {
      if (generation !== generationRef.current || !mountedRef.current) return
      currentUtteranceRef.current = null
      setIsSpeaking(false)
      setIsPaused(false)
      setActiveMessageId(null)
      setError(event?.error === 'not-allowed' ? 'interactionRequired' : 'playbackFailed')
    }
    try {
      synthesis.speak(utterance)
      return true
    } catch {
      currentUtteranceRef.current = null
      setIsSpeaking(false)
      setActiveMessageId(null)
      setError('playbackFailed')
      return false
    }
  }, [allowRemoteVoices, availableVoices, selectedVoiceURI, speechRate, stop, volume])

  const pause = useCallback(() => {
    if (!isSpeaking || isPaused) return
    try {
      window.speechSynthesis?.pause()
      setIsPaused(true)
    } catch {
      setError('playbackFailed')
    }
  }, [isPaused, isSpeaking])

  const resume = useCallback(() => {
    if (!isPaused) return
    try {
      window.speechSynthesis?.resume()
      setIsPaused(false)
    } catch {
      setError('playbackFailed')
    }
  }, [isPaused])

  const repeat = useCallback(() => {
    if (!repeatTargetRef.current) return false
    return speak(repeatTargetRef.current.text, repeatTargetRef.current.language)
  }, [speak])

  const clearReplayTarget = useCallback(() => {
    repeatTargetRef.current = null
    setActiveMessageId(null)
  }, [])

  const selectVoice = useCallback((voiceURI) => {
    setSelectedVoiceURI(voiceURI || '')
    setError(null)
  }, [])

  const setSpeechRate = useCallback((rate) => {
    const numericRate = Number(rate)
    if ([0.75, 0.9, 1, 1.1, 1.25].includes(numericRate)) setSpeechRateState(numericRate)
  }, [])

  const setSpeechVolume = useCallback((nextVolume) => {
    const numericVolume = Number(nextVolume)
    if (Number.isFinite(numericVolume)) setVolumeState(Math.min(1, Math.max(0, numericVolume)))
  }, [])

  const setAutoSpeak = useCallback((enabled) => setAutoSpeakState(Boolean(enabled)), [])

  return {
    isSupported,
    availableVoices,
    selectedVoice,
    selectedVoiceURI,
    isSpeaking,
    isPaused,
    activeMessageId,
    speechRate,
    volume,
    autoSpeak,
    allowRemoteVoices,
    setAllowRemoteVoices,
    error,
    speak,
    stop,
    pause,
    resume,
    repeat,
    clearReplayTarget,
    selectVoice,
    setSpeechRate,
    setSpeechVolume,
    setAutoSpeak,
  }
}
