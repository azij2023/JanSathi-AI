import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, Mic, Square, Trash2, Upload, AudioLines } from 'lucide-react'
import { apiClient } from '../services/api'
import { microphoneConstraints } from '../utils/recognition'
import { supportedRecorderOptions } from '../hooks/useVoiceRecorder'
import './speechTest.css'

const endpoint = '/api/v1/speech-test'
const languages = { hi: 'Hindi', hinglish: 'Hinglish', en: 'English' }
const warnings = {
  empty: 'No words detected', low_volume: 'Quiet recording', clipping: 'Possible distortion',
  unexpected_script: 'Unexpected script. Try Hindi on this same clip.', repetition: 'Repeated text',
  uncertain_language: 'Language uncertain', weak_audio: 'Unclear speech',
}

function Facts({ values }) {
  return <div className="st-facts">{Object.entries(values).map(([key, value]) =>
    <span key={key}>{key.replace('doc:', '').replaceAll('_', ' ')} <b>{String(value).replaceAll('_', ' ')}</b></span>)}
    {!Object.keys(values).length && <span>No marked facts</span>}
  </div>
}

function Result({ row, indic }) {
  const title = indic[row.model]?.name || (row.model.startsWith('vosk') ? 'Vosk Hindi' : row.model)
  if (row.error) return <article><h3>{title}</h3><p role="alert">Could not run this model ({row.error.replaceAll('_', ' ')}). Try Base or a shorter clip.</p></article>
  const flags = [...row.review_reasons, ...row.signal_warnings]
  return <article>
    <h3>{title} <small>{row.effective_language || '—'} · {row.processing_time_ms} ms</small></h3>
    <p dir="auto">{row.transcript || 'No transcript'}</p>
    {row.roman && <p><b>Roman Hindi</b> {row.roman}</p>}
    {flags.length > 0 && <p className="st-warning">{flags.map(code => warnings[code] || code).join(' · ')}</p>}
    <details><summary>Normalized transcript</summary><p dir="auto">{row.normalized || '—'}</p></details>
    {row.income_status !== 'absent' && <p>
      Income interpretation · {row.income_status} {row.candidate != null && <b>{row.candidate} · {row.currency}</b>}
      {row.currency === 'conflict' && ' · Confirm whether you meant Indian rupees.'}
      {row.currency && row.currency !== 'INR' && ' No INR amount accepted.'}
    </p>}
    {row.clarification_required && <p className="st-warning">Review the wording and numbers. Replay the clip or try another recognition language.</p>}
    <h4>Extracted information</h4><Facts values={row.extracted}/>
    {['correct','missing','incorrect'].map(key => <p key={key}><b>{key[0].toUpperCase()+key.slice(1)}</b> · {row[key].map(k => k.replaceAll('_',' ')).join(', ') || '—'}</p>)}
    <p>{row.mismatches.length ? 'Check ' + row.mismatches.join(', ').replaceAll('_', ' ') : 'Expected fields match · No facts confirmed in this test'}</p>
    <dl>
      {Object.entries(row.errors).map(([name, [n, d]]) => <div key={name}>
        <dt>{name.replace('_', ' ').toUpperCase()}</dt><dd>{d ? (100*n/d).toFixed(1)+'%' : '—'} ({n}/{d})</dd>
      </div>)}
      <div><dt>Output script</dt><dd>{row.output_script}</dd></div>
      <div><dt>Audio duration</dt><dd>{row.audio_duration_seconds.toFixed(2)} s</dd></div>
      <div><dt>Preprocessing</dt><dd>{row.preprocessing_ms} ms</dd></div>
      <div><dt>Initialization</dt><dd>{row.initialization_ms} ms</dd></div>
      <div><dt>Total with preprocessing</dt><dd>{row.total_ms} ms</dd></div>
      <div><dt>Including model load</dt><dd>{row.wall_ms} ms</dd></div>
      <div><dt>Process memory after run</dt><dd>{row.process_mib} MiB</dd></div>
    </dl>
  </article>
}

function Lab({ config }) {
  const [language, setLanguage] = useState('hi')
  const [mode, setMode] = useState('hi')
  const [model, setModel] = useState('both')
  const [index, setIndex] = useState(0)
  const [clip, setClip] = useState(null)
  const playback = useRef('')
  const [results, setResults] = useState(null)
  const [phase, setPhase] = useState('')
  const [error, setError] = useState('')
  const current = useRef({})
  const [extended, setExtended] = useState(false)
  const cases = (extended ? config.additional : config.cases).filter(c => c.language === language)
  const item = cases[index]
  const hindiOnly = !['base', 'small', 'both'].includes(model)
  const indic = Object.entries(config.indic)
  const missing = indic.filter(([, provider]) => !provider.available)
  const busy = !!phase
  const recording = phase === 'recording'

  function releaseClip() {
    if (playback.current) URL.revokeObjectURL(playback.current)
    playback.current = ''
  }

  useEffect(() => () => {
    current.current.dispose?.()
    releaseClip()
    current.current = {}
  }, [])

  function clear() {
    current.current.dispose?.()
    releaseClip()
    current.current = {}
    setPhase('')
    setClip(null)
    setResults(null)
    setError('')
  }

  function select(nextLanguage, nextIndex) {
    clear()
    if (nextLanguage === 'en' && hindiOnly) setModel('both')
    if (language !== nextLanguage) setMode(nextLanguage === 'en' ? 'en' : 'hi')
    setLanguage(nextLanguage)
    setIndex(nextIndex)
  }

  function accept(blob) {
    if (!blob.size || blob.size > config.bytes) return setError('Choose a non-empty clip within the file limit.')
    playback.current = URL.createObjectURL(blob)
    setClip({ blob, url: playback.current })
  }

  async function start() {
    clear()
    const task = current.current
    setPhase('requesting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: microphoneConstraints })
      const release = () => stream.getTracks().forEach(track => track.stop())
      if (task !== current.current) return release()
      task.dispose = release
      const recorder = new MediaRecorder(stream, supportedRecorderOptions())
      const chunks = []
      task.stop = () => { if (recorder.state === 'recording') recorder.stop() }
      task.dispose = () => { clearTimeout(task.timer); task.stop(); release() }
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data) }
      recorder.onerror = () => {
        if (task === current.current) { clear(); setError('Recording failed. Please try again.') }
      }
      recorder.onstop = () => {
        task.dispose()
        if (task !== current.current) return
        setPhase('')
        accept(new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type }))
        current.current = {}
      }
      recorder.start(250)
      task.timer = setTimeout(task.stop, Math.max(500, config.seconds*1000 - 350))
      setPhase('recording')
    } catch {
      if (current.current === task) { clear(); setError('Microphone unavailable. Check permission or select an audio file.') }
    }
  }

  async function compare() {
    const task = current.current
    const controller = new AbortController()
    task.dispose = () => controller.abort()
    setPhase('comparing')
    setResults(null)
    setError('')
    try {
      const { data } = await apiClient.post(endpoint + '/' + item.id, clip.blob, {
        params: { language: mode, model }, signal: controller.signal, timeout: 190000, withCredentials: false,
        headers: { 'Content-Type': clip.blob.type || 'audio/wav' },
      })
      if (current.current === task) setResults(data)
    } catch (e) {
      if (current.current === task) setError(e.status === 429 ? 'Comparison busy. Try again shortly.'
        : 'Could not compare. Check the audio format, duration and local server.')
    } finally {
      if (current.current === task) setPhase('')
    }
  }

  return <>
    <div className="st-head"><div><span>LOCAL DEVELOPMENT · SPEECH LAB</span>
      <h1>Test speech recognition</h1></div><a href="/evaluation">Evaluation dashboard →</a></div>
    <p>Use the fictional prompts or authorized audio. Playback stays here. Run comparison sends the clip only to this local server. No recording is saved or sent to chat.</p>
    <section className="st-card">
      <b>Read the line aloud, finish the recording, then compare the models.</b>
      <p>Line boliye, recording rokiye, phir models compare kijiye.</p>
      <p lang="hi">वाक्य बोलें, रिकॉर्डिंग रोकें और फिर तुलना करें।</p>
      {config.additional?.length > 0 && <label><input type="checkbox" checked={extended} disabled={busy}
        onChange={e => { select(language, 0); setExtended(e.target.checked) }}/> Use additional Step 19.7B prompts</label>}
      <div className="st-controls">
        <label>Test set<select value={language} disabled={busy} onChange={e => select(e.target.value, 0)}>
          {Object.entries(languages).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
        <label>Recognition language<select value={mode} disabled={busy} onChange={e => {
            if (e.target.value !== 'hi' && hindiOnly) setModel('both')
            setMode(e.target.value); setResults(null)
          }}>
          <option value="hi">Hindi</option><option value="en">English</option><option value="auto">Automatic</option>
        </select></label>
        <label>Speech model<select value={model} disabled={busy} onChange={e => { setModel(e.target.value); setResults(null) }}>
          <option value="hindi_all" disabled={missing.length > 0 || !config.vosk || mode !== 'hi'}>All 7 Hindi decoders</option>
          {indic.map(([id, provider]) =>
            <option key={id} value={id} disabled={!provider.available || mode !== 'hi'}>
              {provider.name}{!provider.available && ' · unavailable'}</option>)}
          <option value="hindi_trio" disabled={!config.vosk || mode !== 'hi'}>Base, Small &amp; Vosk Hindi</option>
          <option value="vosk_hi" disabled={!config.vosk || mode !== 'hi'}>Vosk Hindi</option>
          <option value="both">Base then Small</option><option value="base">Base</option><option value="small">Small</option>
        </select></label>
      </div>
      <p>Choose Hindi recognition for IndicConformer and Vosk. Compare the same clip in English with Small for mixed speech. Check amounts and missing documents.</p>
      {(missing.length > 0 || !config.vosk) && <details><summary>Local model setup</summary>
        {missing.length > 0 && <p>Install the approved AI4Bharat snapshots and enable INDIC_SPEECH_ENABLED. Unavailable models stay disabled.</p>}
        {!config.vosk && <p>Vosk Hindi requires the local worker and VOSK_HINDI_LAB.</p>}
      </details>}
      <div className="st-progress">Test {index+1} of {cases.length}<progress value={index+1} max={cases.length}/></div>
      <div className="st-body"><div><h4>Read aloud</h4><h2>{item.roman}</h2>
        {language === 'hi' && <details><summary>Original Hindi</summary><p lang="hi">{item.reference}</p></details>}
        {language !== 'en' && <p>{item.meaning}</p>}
        <h4>Expected information</h4><Facts values={item.expected}/>
      </div><div className="st-record">
        <button className={'st-mic '+phase} disabled={busy && !recording} onClick={() => recording ? current.current.stop() : start()}>
          {recording ? <Square size={30}/> : <Mic size={32}/>}
          <span>{recording ? 'Stop recording' : clip ? 'Record again' : 'Start recording'}</span>
        </button>
        <label className="st-file"><Upload size={16}/> Select audio file
          <input type="file" accept="audio/*" disabled={busy} onChange={e => {
            const file = e.target.files[0]
            if (file) { clear(); accept(file) }
            e.target.value = ''
          }}/>
        </label>
        <small>Up to {config.seconds} s · {config.bytes/1048576} MB</small>
      </div></div>
      {clip && <audio controls src={clip.url} aria-label="Play recording"/>}
      <div className="st-actions">
        <button disabled={busy || index === 0} onClick={() => select(language, index-1)}><ArrowLeft size={16}/>Previous</button>
        <button className="st-primary" disabled={!clip || busy} onClick={compare}><AudioLines size={17}/>
          {phase === 'comparing' ? 'Comparing…' : 'Run comparison'}</button>
        <button disabled={busy || index+1 === cases.length} onClick={() => select(language, index+1)}>Next<ArrowRight size={16}/></button>
      </div>
      <div className="st-clean"><button disabled={!clip && !busy && !error} onClick={clear}><Trash2 size={15}/>Delete clip</button>
        <button onClick={() => { select('hi', 0); setMode('hi'); setModel('both') }}>Reset test</button></div>
      {error && <p role="alert" className="st-warning">{error}</p>}
    </section>
    {results && <section aria-live="polite" className="st-results">
      <h2>Recognition results</h2><p>Reference · {item.reference}</p>
      {results.disagreements.length > 0 && <p role="alert" className="st-warning">Models disagree. Please clarify {results.disagreements.join(', ').replaceAll('_',' ')} before using these details. No answer has been selected.</p>}
      <div className={results.results.length === 3 ? "st-trio" : ""}>{results.results.map(row => <Result key={row.model} row={row} indic={config.indic}/>)}</div>
      <p>WER counts word edits and CER counts character edits. Lower is better. Memory covers the backend for Whisper and the isolated worker for Vosk and IndicConformer. Changing tests clears the clip.</p>
    </section>}
  </>
}

export default function SpeechTest() {
  const server = new URL(apiClient.defaults.baseURL, window.location.href)
  if (!['localhost', '127.0.0.1', '[::1]'].includes(server.hostname)) {
    return <p role="status">Speech testing requires a local server.</p>
  }
  return <LocalTest />
}

function LocalTest() {
  const [state, setState] = useState(null)
  useEffect(() => {
    const controller = new AbortController()
    apiClient.get(endpoint+'/references', { signal: controller.signal, withCredentials: false })
      .then(({ data }) => { if (!controller.signal.aborted) setState(data) })
      .catch(() => { if (!controller.signal.aborted) setState(false) })
    return () => controller.abort()
  }, [])
  return <div className="page-wrap st" lang="en">{state ? <Lab config={state}/> :
    <p role="status">{state === null ? 'Loading…' : 'Speech testing is unavailable.'}</p>}</div>
}
