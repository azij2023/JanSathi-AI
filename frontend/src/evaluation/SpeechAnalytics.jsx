import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { Resource } from './shared'
import { useResource } from './data'
import './speech.css'

const series = {
  base: ['Base', '#173d60'], small: ['Small', '#098578'], vosk_hi: ['Vosk', '#a35b14'],
  indic_hi: ['Hindi CTC', '#7355ae'], indic_hi_rnnt: ['Hindi RNN-T', '#ae4462'],
  indic_multi: ['600M CTC', '#267db2'], indic_multi_rnnt: ['600M RNN-T', '#677b21'],
}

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
  const graph = (human ? ['wer', 'normalized_wer', 'cer', 'normalized_cer'] :
    ['f1', 'numeric', 'normalized_wer', 'unexpected_script']).map(key => ({
    label: rates[key], ...Object.fromEntries(selected.map(row => [row.model, rate(row, key)])),
  })).filter(row => selected.some(g => Number.isFinite(row[g.model])))
  const archived = indian && (language === 'en' || mode === 'auto' || !['clean', 'development', 'held'].includes(condition))
  const stats = [
    ...Object.entries(indian ? indianRates : rates).map(([key, title]) => [title, row => format(rate(row, key), '%')]),
    ['Warm runs', row => row.warm],
    ['Warm median', row => format(row.median_ms, ' ms')],
    ['Warm p95', row => format(row.p95_ms, ' ms')],
    ['Real-time factor', row => format(row.rtf, '×')],
    ...(archived ? [] : [['Cold first call¹', row => format(summary.startup[row.model].first_ms, ' ms')],
    ['Peak process¹', row => format(summary.startup[row.model].peak_mib, ' MiB')]]),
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
      'Piper Pratham · synthetic Hindi voice'} · {selected[0]?.count} runs per model{archived && ' · earlier 19.7B measurements'}</p>
    <div className={selected.length > 3 ? "ev-many" : "ev-grid"}>
      <div>
        <h3>{names[language]} · {(indian ? newConditions : conditions)[condition]}</h3>
        <div className="ev-chart">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={graph} layout="vertical" margin={{ right: 26 }}>
              <CartesianGrid horizontal={false} stroke="#e3eaf0"/>
              <XAxis type="number" unit="%" domain={[0, max => Math.max(100, max)]}/>
              <YAxis type="category" dataKey="label" width={118} tick={{ fill: '#344f68' }}/>
              <Tooltip formatter={v => format(v, '%')}/><Legend/>
              {selected.map(({ model }) => <Bar key={model} dataKey={model} name={series[model][0]}
                fill={series[model][1]} isAnimationActive={false} radius={[0,4,4,0]}/> )}
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p>Lower word and character error rates (WER, CER) are better. Higher F1 and number accuracy are better. Errors can exceed 100% with extra words.</p>
        <p>Stress variants reuse two recordings per language. Synthetic voices cannot measure microphone accuracy. A dash means unavailable.</p>
      </div>
      <div className="ev-scores" tabIndex={0} role="region" aria-label="Speech measurements">
        <table><thead><tr><th>Measurement</th>
          {selected.map(g => <th key={g.model}>{series[g.model][0]}</th>)}</tr></thead>
          <tbody>{stats.map(([title, value]) => <tr key={title}><th>{title}</th>
            {selected.map(g => <td key={g.model}>{value(g)}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </div>
    {!archived && <p>¹ Whole benchmark run · {summary.hardware}. General default <b>{summary.recommendation}</b>.</p>}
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
    {indian && <p>Choose forced Hindi to compare Whisper, Vosk and both IndicConformer models.
      Hindi and 600M each have a CTC and an RNN-T decoder. For Hinglish, also compare forced English.
      600M RNN-T led critical F1 for mixed speech on one synthetic voice. Normalized scores use approximate Roman transcription.</p>}
    <Resource state={state}>{summary => <Comparison key={String(indian)} indian={indian} summary={summary}/>}</Resource>
  </section>
}
