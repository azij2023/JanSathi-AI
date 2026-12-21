import { useChat } from '../hooks/useChat'
import JourneyProgress from '../components/journey/JourneyProgress'
import ReadinessPanel from '../components/journey/ReadinessPanel'
import VoiceAssistant from '../components/assistant/VoiceAssistant'

function AssistantPage({ language, t }) {
  const { workspaceKey } = useChat()
  return (
    <div className="page-wrap assistant-page" lang={language === 'hi' ? 'hi' : 'en'}>
      <div className="page-intro">
        <span className="eyebrow"><span className="eyebrow-line" />{t.pageEyebrow}</span>
        <h1>{t.assistantTitle}</h1>
        <p>{t.assistantIntro}</p>
      </div>
      <div className="assistant-layout">
        <JourneyProgress t={t} />
        <VoiceAssistant key={workspaceKey} language={language} t={t} />
        <ReadinessPanel t={t} />
      </div>
    </div>
  )
}

export default AssistantPage
