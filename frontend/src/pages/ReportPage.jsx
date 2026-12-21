import { reportKey } from '../services/report'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, RefreshCw } from 'lucide-react'
import SavedSessionsPanel from '../components/assistant/SavedSessionsPanel'
import ReportView from '../components/report/ReportView'
import { useChat } from '../hooks/useChat'
import { reportLabels } from '../i18n/report'
import { getCaseReport } from '../services/api'

export function ReportState({ language, data, error }) {
  const t = reportLabels(language)
  if (error) return <p role="alert">{t.failed}</p>
  if (!data) return <p role="status">{t.loading}</p>
  return <ReportView data={data} />
}

function CurrentReport({ id, language }) {
  const [result, setResult] = useState({})
  useEffect(() => {
    const controller = new AbortController()
    getCaseReport(id, language, controller.signal)
      .then(data => { if (!controller.signal.aborted) setResult({ data }) })
      .catch(() => { if (!controller.signal.aborted) setResult({ error: true }) })
    return () => controller.abort()
  }, [id, language])
  return <ReportState language={language} {...result} />
}

export default function ReportPage({ language }) {
  const chat = useChat()
  const { sessionId, isProcessing, progressBusy } = chat
  const [refresh, setRefresh] = useState(0)
  const reload = () => setRefresh(n => n + 1)
  const t = reportLabels(language)
  return <div className="case-wrap">
    <div className="case-tools">
      <Link to="/"><ArrowLeft size={16} />{t.back}</Link>
      {sessionId && <button onClick={reload}><RefreshCw size={16} />{t.refresh}</button>}
    </div>
    <SavedSessionsPanel language={language} onSwitch={reload} />
    {isProcessing || progressBusy ? <ReportState language={language} />
      : sessionId ? <CurrentReport key={reportKey(chat, language, refresh)} id={sessionId} language={language} />
        : <article className="case-sheet"><h1>{t.noReport}</h1><p>{t.reportEmpty}</p></article>}
  </div>
}
