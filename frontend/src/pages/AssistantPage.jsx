import { useCitizenReport } from '../hooks/useCitizenReport'
import { reportKey } from '../services/report'
import { Link } from 'react-router-dom'
import { useChat } from '../hooks/useChat'
import JourneyProgress from '../components/journey/JourneyProgress'
import ReadinessPanel from '../components/journey/ReadinessPanel'
import VoiceAssistant from '../components/assistant/VoiceAssistant'

function AssistantPage({ language, t, demoEnabled, settings }) {
  const chat = useChat()
  const { sessionId, isProcessing, progressBusy } = chat
  const active = sessionId && !isProcessing && !progressBusy
  const { workspaceKey } = chat
  return (
    <div className="page-wrap assistant-page" lang={language === 'hi' ? 'hi' : 'en'}>
      <div className="page-intro">
        <span className="eyebrow"><span className="eyebrow-line" />{t.pageEyebrow}</span>
        <h1>{t.assistantTitle}</h1>
        <p>{t.assistantIntro}</p>
        {import.meta.env.DEV && demoEnabled && <Link to="/demo" className="demo-entry">
          {{ en: 'Try interactive demo', hi: 'इंटरैक्टिव डेमो आज़माएँ', hinglish: 'Interactive demo try karein' }[language]} →
        </Link>}
      </div>
      <div className="assistant-layout">
        <JourneyProgress t={t} preparing={Boolean(chat.sessionId)} field={chat.messages.at(-1)?.expected?.field} />
        <VoiceAssistant settings={settings} key={workspaceKey} language={language} t={t} />
        {active ? <Overview key={reportKey(chat, language, 0)} id={chat.sessionId} language={language} t={t} />
          : <ReadinessPanel t={t} loading={Boolean(chat.sessionId)} />}
      </div>
    </div>
  )
}

function Overview({ id, language, t }) {
  const { data, error } = useCitizenReport(id, language)
  return <ReadinessPanel t={t} language={language} preparation={data} loading={!data && !error} error={error} />
}

export default AssistantPage
