import { useCallback, useEffect, useRef, useState } from 'react'
import { transcribeAudio } from '../services/api'

const MAX_RECORDING_SECONDS = 30

function supportedRecorderOptions() {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') return undefined
  const candidates = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/ogg;codecs=opus',
    'audio/ogg',
    'audio/mp4',
  ]
  const mimeType = candidates.find((candidate) => MediaRecorder.isTypeSupported(candidate))
  return mimeType ? { mimeType } : undefined
}

function recordingError(error) {
  if (error?.name === 'NotAllowedError' || error?.name === 'SecurityError') return 'permissionDenied'
  if (error?.name === 'NotFoundError' || error?.name === 'DevicesNotFoundError') return 'microphoneUnavailable'
  if (error?.kind === 'timeout') return 'timeout'
  if (error?.kind === 'network') return 'network'
  if (error?.kind === 'validation') return 'validation'
  if (error?.kind === 'server' || error?.kind === 'request') return 'server'
  if (error?.kind === 'cancelled') return null
  return 'generic'
}

export function useVoiceRecorder() {
  const [status, setStatus] = useState('idle')
  const [durationSeconds, setDurationSeconds] = useState(0)
  const [level, setLevel] = useState(0)
  const [errorCode, setErrorCode] = useState(null)
  const [transcript, setTranscript] = useState(null)
  const statusRef = useRef('idle')
  const streamRef = useRef(null)
  const recorderRef = useRef(null)
  const chunksRef = useRef([])
  const timerRef = useRef(null)
  const meterFrameRef = useRef(null)
  const audioContextRef = useRef(null)
  const audioSourceRef = useRef(null)
  const requestControllerRef = useRef(null)
  const generationRef = useRef(0)
  const startedAtRef = useRef(0)
  const cancelledRef = useRef(false)

  const updateStatus = useCallback((nextStatus) => {
    statusRef.current = nextStatus
    setStatus(nextStatus)
  }, [])

  const cleanupMedia = useCallback(() => {
    if (timerRef.current !== null) window.clearInterval(timerRef.current)
    timerRef.current = null
    if (meterFrameRef.current !== null) window.cancelAnimationFrame(meterFrameRef.current)
    meterFrameRef.current = null
    try { audioSourceRef.current?.disconnect() } catch { /* already disconnected */ }
    audioSourceRef.current = null
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      void audioContextRef.current.close().catch(() => {})
    }
    audioContextRef.current = null
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
    recorderRef.current = null
    setLevel(0)
  }, [])

  const startMeter = useCallback((stream) => {
    const AudioContextType = window.AudioContext || window.webkitAudioContext
    if (!AudioContextType) return
    let context
    try {
      context = new AudioContextType()
      const analyser = context.createAnalyser()
      analyser.fftSize = 256
      const source = context.createMediaStreamSource(stream)
      source.connect(analyser)
      audioContextRef.current = context
      audioSourceRef.current = source
      const samples = new Uint8Array(analyser.fftSize)
      const sampleLevel = () => {
        analyser.getByteTimeDomainData(samples)
        let squareSum = 0
        for (const sample of samples) {
          const normalized = (sample - 128) / 128
          squareSum += normalized * normalized
        }
        setLevel(Math.min(1, Math.sqrt(squareSum / samples.length) * 4))
        meterFrameRef.current = window.requestAnimationFrame(sampleLevel)
      }
      meterFrameRef.current = window.requestAnimationFrame(sampleLevel)
    } catch {
      if (context && context.state !== 'closed') void context.close().catch(() => {})
      // Recording still works when Web Audio metering is unavailable.
    }
  }, [])

  const stopRecording = useCallback(() => {
    const recorder = recorderRef.current
    if (recorder && recorder.state !== 'inactive') recorder.stop()
  }, [])

  const cancelRecording = useCallback(() => {
    generationRef.current += 1
    cancelledRef.current = true
    requestControllerRef.current?.abort()
    requestControllerRef.current = null
    const recorder = recorderRef.current
    if (recorder && recorder.state !== 'inactive') {
      recorder.onstop = null
      try { recorder.stop() } catch { /* the browser may already have stopped it */ }
    }
    chunksRef.current = []
    cleanupMedia()
    setDurationSeconds(0)
    setTranscript(null)
    setErrorCode(null)
    updateStatus('idle')
  }, [cleanupMedia, updateStatus])

  const startRecording = useCallback(async (language) => {
    if (statusRef.current === 'requesting' || statusRef.current === 'recording' || statusRef.current === 'processing') return false
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setErrorCode('unsupported')
      updateStatus('error')
      return false
    }

    const generation = generationRef.current + 1
    generationRef.current = generation
    cancelledRef.current = false
    chunksRef.current = []
    setTranscript(null)
    setErrorCode(null)
    setDurationSeconds(0)
    updateStatus('requesting')

    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      if (generation !== generationRef.current) {
        stream.getTracks().forEach((track) => track.stop())
        return false
      }

      const options = supportedRecorderOptions()
      const recorder = options ? new MediaRecorder(stream, options) : new MediaRecorder(stream)
      streamRef.current = stream
      recorderRef.current = recorder
      startedAtRef.current = Date.now()
      startMeter(stream)
      recorder.ondataavailable = (event) => {
        if (event.data?.size) chunksRef.current.push(event.data)
      }
      recorder.onstop = async () => {
        const chunks = chunksRef.current
        chunksRef.current = []
        cleanupMedia()
        if (generation !== generationRef.current || cancelledRef.current) return
        const blob = new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type || 'application/octet-stream' })
        if (!blob.size) {
          setErrorCode('recordingFailed')
          updateStatus('error')
          return
        }

        updateStatus('processing')
        const controller = new AbortController()
        requestControllerRef.current = controller
        try {
          const response = await transcribeAudio(blob, language, controller.signal)
          if (generation !== generationRef.current || controller.signal.aborted) return
          if (!response.speech_detected || !response.transcript.trim()) {
            setErrorCode('noSpeech')
            updateStatus('error')
            return
          }
          setTranscript(response.transcript)
          updateStatus('transcribed')
        } catch (error) {
          if (generation !== generationRef.current || controller.signal.aborted) return
          setErrorCode(recordingError(error))
          updateStatus('error')
        } finally {
          if (generation === generationRef.current) requestControllerRef.current = null
        }
      }
      recorder.onerror = () => {
        if (generation !== generationRef.current) return
        cleanupMedia()
        setErrorCode('recordingFailed')
        updateStatus('error')
      }
      recorder.start(250)
      updateStatus('recording')
      timerRef.current = window.setInterval(() => {
        const elapsed = Math.min(MAX_RECORDING_SECONDS, Math.floor((Date.now() - startedAtRef.current) / 1000))
        setDurationSeconds(elapsed)
        if (elapsed >= MAX_RECORDING_SECONDS) stopRecording()
      }, 250)
      return true
    } catch (error) {
      stream?.getTracks().forEach((track) => track.stop())
      cleanupMedia()
      if (generation !== generationRef.current) return false
      setErrorCode(recordingError(error))
      updateStatus('error')
      return false
    }
  }, [cleanupMedia, startMeter, stopRecording, updateStatus])

  const clearTranscript = useCallback(() => {
    setTranscript(null)
    setErrorCode(null)
    setDurationSeconds(0)
    updateStatus('idle')
  }, [updateStatus])

  useEffect(() => () => {
    generationRef.current += 1
    cancelledRef.current = true
    requestControllerRef.current?.abort()
    const recorder = recorderRef.current
    if (recorder && recorder.state !== 'inactive') {
      recorder.onstop = null
      try { recorder.stop() } catch { /* already stopped */ }
    }
    cleanupMedia()
  }, [cleanupMedia])

  return {
    status,
    durationSeconds,
    level,
    errorCode,
    transcript,
    startRecording,
    stopRecording,
    cancelRecording,
    clearTranscript,
    maxRecordingSeconds: MAX_RECORDING_SECONDS,
  }
}

export default useVoiceRecorder
