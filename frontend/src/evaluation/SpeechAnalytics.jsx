import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { Resource } from './shared'
import { useResource } from './data'
import './speech.css'

const names = { hi: 'Hindi', hinglish: 'Hinglish', en: 'English' }
const conditions = { clean: 'Clean', paired_clean: 'Stress reference', noisy: 'Added noise · 10 & 20 dB',
  quiet: 'Quiet', fast: 'Faster', slow: 'Slower', leading: 'Initial silence', trailing: 'Trailing silence' }
const modes = { hi: 'Forced Hindi', en: 'Forced English', auto: 'Automatic' }
const rates = { wer: 'Raw WER', cer: 'Raw CER', normalized_wer: 'Normalized WER', normalized_cer: 'Normalized CER',
  f1: 'Critical F1', numeric: 'Numbers', negation: 'Negation', correction: 'Corrections',
  unexpected_script: 'Unexpected script', empty: 'Empty', repetition: 'Repetition' }
const format = (n, unit='') => Number.isFinite(n) ? Number(n.toFixed(2))+unit : '—'
const rate = (row, name) => row?.rates[name]?.[2]

const indianRates = { ...rates, income: 'Income', currency: 'INR recognized', owner: 'Owner',
  period: 'Period', marks: 'Marks', education: 'Class', documents: 'Documents',
  false_fact: 'False fact', false_zero: 'False zero', review: 'Review flag', failure: 'Run failure' }
const newConditions = { clean: 'Clean', development: 'Development', held: 'Held out',
  noise10: 'Noise · 10 dB', noise20: 'Noise · 20 dB', ...Object.fromEntries(
    Object.entries(conditions).filter(([k]) => !['paired_clean','noisy'].includes(k))) }

function Comparison({ summary, indian }) {
  const [source, setSource] = useState('synthetic')
  const [language, setLanguage] = useState('hi')
  const [condition, setCondition] = useState('clean')
  const [mode, setMode] = useState('hi')
  const human = source === 'human'
  const available = summary.groups.filter(g => g.source === source && g.language === language && g.condition === condition)
  const selected = available.filter(g => g.mode === mode)
  const base = selected.find(g => g.model === 'base')
  const small = selected.find(g => g.model === 'small')
  const vosk = selected.find(g => g.model === 'vosk_hi')
  const graph = (human ? ['wer', 'normalized_wer', 'cer', 'normalized_cer'] :
    ['f1', 'numeric', 'normalized_wer', 'unexpected_script']).map(key => ({
    label: rates[key], Base: rate(base, key), Small: rate(small, key), Vosk: rate(vosk, key),
  })).filter(row => [row.Base, row.Small].some(Number.isFinite))
  const stats = [
    ...Object.entries(indian ? indianRates : rates).map(([key, title]) => [title, row => format(rate(row, key), '%')]),
    ['Warm median', row => format(row.median_ms, ' ms')],
    ['Warm p95', row => format(row.p95_ms, ' ms')],
    ['Real-time factor', row => format(row.rtf, '×')],
    ['Cold first call¹', row => format(summary.startup[row.model].first_ms, ' ms')],
    ['Peak process¹', row => format(summary.startup[row.model].peak_mib, ' MiB')],
  ]
  function change(lang, type) {
    setLanguage(lang)
    setSource(type)
    setMode(lang === 'en' ? 'en' : 'hi')
    setCondition('clean')
  }
  return <>
    <div className="ev-tools">
      <label>Audio source<select value={source} onChange={e => change(language === 'hinglish' ? 'hi' : language, e.target.value)}>
        <option value="synthetic">Synthetic prompts</option><option value="human">FLEURS · human</option>
      </select></label>
      <label>Language<select value={language} onChange={e => change(e.target.value, source)}>
        {Object.keys(names).filter(k => !human || k !== 'hinglish').map(k => <option key={k} value={k}>{names[k]}</option>)}
      </select></label>
      <label>Audio condition<select value={condition} disabled={human} onChange={e => {
        setCondition(e.target.value); setMode(language === 'en' ? 'en' : 'hi')
      }}>
        {Object.entries(indian ? newConditions : conditions).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
      <label>Decoding<select value={mode} onChange={e => setMode(e.target.value)}>
        {Object.keys(modes).filter(k => available.some(g => g.mode === k)).map(k =>
          <option key={k} value={k}>{modes[k]}</option>)}
      </select></label>
    </div>
    <p>{human ? 'Google FLEURS · read speech · CC BY 4.0 · no task labels' :
      language === 'en' ? 'Microsoft David · US voice reading Indian expressions' :
      'Piper Pratham · synthetic Hindi voice'} · {base?.count} runs per model · {base?.warm} warm</p>
    <div className="ev-grid">
      <div>
        <h3>{names[language]} · {(indian ? newConditions : conditions)[condition]}</h3>
        <div className="ev-chart">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={graph} layout="vertical" margin={{ right: 26 }}>
              <CartesianGrid horizontal={false} stroke="#e3eaf0"/>
              <XAxis type="number" unit="%" domain={[0, max => Math.max(100, max)]}/>
              <YAxis type="category" dataKey="label" width={118} tick={{ fill: '#344f68' }}/>
              <Tooltip formatter={v => format(v, '%')}/><Legend/>
              <Bar dataKey="Base" fill="#173d60" isAnimationActive={false} radius={[0,4,4,0]}/>
              {vosk && <Bar dataKey="Vosk" fill="#a35b14" isAnimationActive={false} radius={[0,4,4,0]}/>}
              <Bar dataKey="Small" fill="#098578" isAnimationActive={false} radius={[0,4,4,0]}/>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p>Lower word and character error rates (WER, CER) are better. Higher F1 and number accuracy are better. Errors can exceed 100% with extra words.</p>
        <p>Stress variants reuse two recordings per language. Synthetic voices cannot measure microphone accuracy. A dash means unavailable.</p>
      </div>
      <div style={{ overflowX: "auto" }}><table><thead><tr><th>Measurement</th><th>Base</th><th>Small</th>{vosk && <th>Vosk</th>}</tr></thead>
        <tbody>{stats.map(([title, value]) => <tr key={title}><th>{title}</th>
          <td>{base ? value(base) : '—'}</td><td>{small ? value(small) : '—'}</td>{vosk && <td>{value(vosk)}</td>}</tr>)}</tbody></table></div>
    </div>
    <p>¹ Whole benchmark run · {summary.hardware}. Recommended default <b>{summary.recommendation}</b>.</p>
  </>
}

export default function SpeechAnalytics() {
  const [indian, setIndian] = useState(false)
  const state = useResource(indian ? 'indian-speech' : 'speech')
  return <section className="ev-box ev-speech">
    <div className="ev-row"><h2>Speech recognition</h2><a className="ev-link" href="/speech-test">Open local speech test →</a></div>
    <div className="ev-tools">
      <button className="ev-link" aria-pressed={!indian} onClick={() => setIndian(false)}>Historical · 19.6</button>
      <button className="ev-link" aria-pressed={indian} onClick={() => setIndian(true)}>Indian speech · 19.7B</button>
    </div>
    {indian && <p>Paired Whisper recordings · fresh trials and rescored earlier runs.
      Both IndicConformer models require authorized access and have no results.
      Choose forced Hindi for Vosk results. Vosk recovered more Hindi numbers but missed negative document statements. Base remains the default. Review amounts and negative statements even after a Small retry.
      Mixed speech uses one synthetic voice. Normalized scores use approximate Roman transcription.</p>}
    <Resource state={state}>{summary => <Comparison key={String(indian)} indian={indian} summary={summary}/>}</Resource>
  </section>
}
