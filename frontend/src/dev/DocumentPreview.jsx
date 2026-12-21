import { useState } from 'react'
import ReadinessPanel from '../components/journey/ReadinessPanel'
import { translations } from '../i18n/translations'
import examples from './documentExamples.json'
import { selectExample } from './preview'
import './documents.css'

const copy = {
  en: ['Fictional demo · Self-reported only', 'No official verification or approved next steps.',
    'Provisional', 'unresolved', 'Optional', 'Available', 'Missing', 'Pending', 'Expired', 'Unknown',
    'Alternative', 'Exempt', 'Clarification needed', 'Authorized review', 'Not applicable'],
  hi: ['काल्पनिक डेमो · स्वयं बताई गई जानकारी', 'कोई आधिकारिक सत्यापन या स्वीकृत अगला कदम उपलब्ध नहीं है।',
    'अस्थायी', 'अनसुलझे', 'वैकल्पिक', 'उपलब्ध', 'नहीं है', 'लंबित', 'अवधि समाप्त', 'अज्ञात',
    'विकल्प', 'छूट', 'जानकारी चाहिए', 'अधिकृत समीक्षा', 'लागू नहीं'],
  hinglish: ['Fictional demo · Aapki batayi details', 'Official verification ya approved next steps available nahi hain.',
    'Provisional', 'baaki', 'Optional', 'Available', 'Nahi hai', 'Pending', 'Expired', 'Pata nahi',
    'Alternative', 'Chhoot', 'Details chahiye', 'Authorized review', 'Laagu nahi'],
}

export default function DocumentPreview() {
  const [language, setLanguage] = useState('en')
  const [index, setIndex] = useState(0)
  const [title, note, provisional, open, optional, available, missing, pending, expired, unknown,
    alternative, EXEMPT, CLARIFICATION_REQUIRED, HUMAN_REVIEW, na] = copy[language]
  const t = { ...translations[language], provisional, open, optional, available, missing, pending, expired,
    unknown, alternative, EXEMPT, CLARIFICATION_REQUIRED, HUMAN_REVIEW, na }
  return (
    <main className="document-preview" lang={language === 'hi' ? 'hi' : 'en'}>
      <h1>{title}</h1><p>{note}</p>
      <div className="preview-controls">
        <select aria-label={t.languageNameLabel} value={language} onChange={e => setLanguage(e.target.value)}>
          {Object.keys(copy).map(l => <option key={l} value={l}>{translations[l].languageName}</option>)}
        </select>
        <select aria-label={t.checklist} value={index} onChange={e => setIndex(Number(e.target.value))}>
          {examples.map((data, i) => <option key={i} value={i}>{i + 1} · {data.primary_action.label[language]}</option>)}
          <option value={-1}>{t.notAssessed}</option>
        </select>
      </div>
      <ReadinessPanel t={t} language={language} assessment={selectExample(examples, index)} />
    </main>
  )
}
