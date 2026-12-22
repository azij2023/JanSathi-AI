import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, FileText, LogOut } from 'lucide-react'
import VoiceAssistant from '../components/assistant/VoiceAssistant'
import ReportView from '../components/report/ReportView'
import { reportLabels } from '../i18n/report'
import { ChatProvider } from '../hooks/ChatProvider'
import { useChat } from '../hooks/useChat'
import { apiClient } from '../services/api'
import { demoClient } from './demoClient'
import { formatIndicator } from './preview'
import './demo.css'

const copy = {
  en: {
    warning: 'Fictional demonstration only. This experience uses synthetic service information and cannot determine official eligibility or approval. Use fictional details.',
    title: 'Student support demo', prototype: 'Fictional demonstration', demoRestart: 'Restart demo',
    exit: 'Exit demo', openReport: 'Open readiness report', candidates: 'Possible pathways',
    welcome: 'Tell me about a fictional student and the support they need. Leave out names, account numbers and document numbers.',
    example: 'Try saying “I need financial help with my daughter’s school fees.”',
    local: 'Local rule-based processing', fallback: 'Local fallback', empty: 'Start with a fictional request. Your report will follow the conversation.',
  },
  hi: {
    warning: 'केवल काल्पनिक प्रदर्शन। यहाँ सेवा की जानकारी काल्पनिक है। इससे आधिकारिक पात्रता या मंज़ूरी तय नहीं होती। केवल काल्पनिक जानकारी दें।',
    title: 'विद्यार्थी सहायता डेमो', prototype: 'काल्पनिक प्रदर्शन', demoRestart: 'डेमो फिर शुरू करें',
    exit: 'डेमो से बाहर जाएँ', openReport: 'तैयारी रिपोर्ट खोलें', candidates: 'संभावित मार्ग',
    welcome: 'किसी काल्पनिक विद्यार्थी की ज़रूरत बताइए। नाम, खाता नंबर या दस्तावेज़ नंबर न दें।',
    example: 'जैसे “मुझे अपने बेटे की पढ़ाई के लिए आर्थिक सहायता चाहिए।”',
    local: 'स्थानीय नियमों से उत्तर', fallback: 'सीमित स्थानीय खोज', empty: 'काल्पनिक अनुरोध से शुरू करें। बातचीत के आधार पर रिपोर्ट बनेगी।',
  },
  hinglish: {
    warning: 'Sirf fictional demo. Service ki jaankari kalpanik hai. Isse official eligibility ya approval decide nahi hota. Sirf fictional details dein.',
    title: 'Student support demo', prototype: 'Fictional demo', demoRestart: 'Demo dobara shuru karein',
    exit: 'Demo se niklein', openReport: 'Readiness report kholein', candidates: 'Possible pathways',
    welcome: 'Ek fictional student ki zaroorat batayein. Naam, account ya document number na dein.',
    example: 'Jaise “Mujhe scholarship ke liye help chahiye.”',
    local: 'Local rules se jawab', fallback: 'Limited local search', empty: 'Fictional request se shuru karein. Baatcheet ke basis par report banegi.',
  },
}

function Report({ language, revision, warning }) {
  const { demo } = useChat()
  const [result, setResult] = useState(null)
  const t = reportLabels(language)
  useEffect(() => {
    const controller = new AbortController()
    demo.report(language, revision, controller.signal)
      .then(data => !controller.signal.aborted && setResult(data))
      .catch(() => !controller.signal.aborted && setResult(false))
    return () => controller.abort()
  }, [language, revision, demo])
  return <div className="case-wrap">
    {result ? <><div className="demo-print-note">{warning}</div><ReportView data={result} /></>
      : <p role="status">{result === false ? t.failed : t.loading}</p>}
  </div>
}

function Overview({ journey, lang, text }) {
  const t = reportLabels(lang)
  const data = journey?.report
  const sources = data?.evidence.length ? data.evidence : journey?.candidate_evidence
  return <section className="panel demo-overview">
    <h2>{text.title}</h2>
    {!data && <><p>{text.empty}</p><blockquote>{text.example}</blockquote></>}
    {data?.metadata.service_name ? <strong className="demo-path">{data.metadata.service_name}</strong>
      : !!journey?.candidates.length && <><h3>{text.candidates}</h3>{journey.candidates.map(c => <p key={c.service_id}>{c.name}</p>)}</>}
    {data && <><h3>{t.documentReady}</h3>
      <strong>{formatIndicator(data.readiness?.document_readiness, t)}</strong>
      {data.checklist.map(d => <div className="demo-proof" key={d.obligation_id}>
        <span>{d.name}</span><b>{t[d.citizen_reported_status]}</b>
      </div>)}
      {data.readiness && <p>{t.self_reported} · {data.authority_disclaimer}</p>}
      {!!sources?.length && <details className="demo-evidence"><summary>{t.sources} ({sources.length})</summary>
        {sources.map(s => <article key={s.source_id}>
          <b>{s.reference} · {s.document_title} · v{s.document_version}</b>
          <small>{s.source_id} · {t.page} {s.page_number} · {s.section_id}</small>
          <p lang={s.language}>{s.original_text}</p>
        </article>)}</details>}
    </>}
  </section>
}

function Workspace({ language, t, settings }) {
  const { journey, workspaceKey, isProcessing, restartConversation } = useChat()
  const [show, setShow] = useState(false)
  const text = copy[language]
  const labels = reportLabels(language)
  const routes = { deterministic: text.local, contextual: text.local, local_fallback: text.fallback }
  return <>
    <div className="demo-bar">
      <div className="demo-warning"><AlertTriangle size={19} /><strong>{text.warning}</strong></div>
      <div className="demo-actions">
        <button type="button" disabled={!journey?.report_available || isProcessing}
          onClick={() => { setShow(!show); window.scrollTo(0, 0) }}>
          {show ? <ArrowLeft size={16} /> : <FileText size={16} />}{show ? labels.back : text.openReport}
        </button>
        <Link to="/" onClick={restartConversation}><LogOut size={16} />{text.exit}</Link>
      </div>
    </div>
    {show && journey
      ? <Report key={language} language={language} revision={journey.report.metadata.report_revision} warning={text.warning} />
      : <div className="page-wrap demo-layout">
        <VoiceAssistant settings={settings} key={workspaceKey} language={language} t={{ ...t, ...text, routes }} />
        <Overview journey={journey} lang={language} text={text} />
      </div>}
  </>
}

export default function DemoPage(props) {
  const demo = useMemo(() => demoClient(apiClient), [])
  return <ChatProvider demo={demo}><Workspace {...props} /></ChatProvider>
}
