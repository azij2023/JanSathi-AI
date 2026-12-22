import { useState } from 'react'
import ReportView from '../components/report/ReportView'

const fixtures = import.meta.glob('../../../evaluation/step17_examples/*.json', { eager: true, import: 'default' })
const names = { en: 'English', hi: 'हिन्दी', hinglish: 'Hinglish', incomplete: 'Incomplete', missing: 'Multiple gaps',
  alternative: 'School letter', exemption: 'Exemption · isolated fixture', review: 'Human review', long: 'Long report · evidence index' }

export default function ReportPreview() {
  const [key, setKey] = useState('en')
  const data = fixtures['../../../evaluation/step17_examples/' + (key === 'long' ? 'en' : key) + '.json']
  if (!data?.metadata?.fictional || !data.metadata.warning) return null
  return <main className="case-wrap">
    <div className="case-tools"><label>Fictional sample <select value={key} onChange={e => setKey(e.target.value)}>
      {Object.entries(names).map(([k, name]) => <option key={k} value={k}>{name}</option>)}
    </select></label></div>
    <ReportView key={key} data={data} includeIndex={key === 'long'} />
  </main>
}
