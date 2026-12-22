import { Printer, Square, Volume2 } from 'lucide-react'
import { useSpeechSynthesis } from '../../hooks/useSpeechSynthesis'
import { reportLabels } from '../../i18n/report'
import { speechTranslations } from '../../i18n/translations'
import ReportSheet from './ReportSheet'

export default function ReportView({ data, includeIndex = false }) {
  const language = data.metadata.preferred_language
  const t = reportLabels(language)
  const speech = useSpeechSynthesis()
  const voice = speechTranslations[language]
  return <>
    <div className="case-tools">
      <button className="print-report" onClick={() => window.print()}><Printer size={16} />{t.print}</button>
      <button disabled={speech.isSpeaking || !speech.isSupported} onClick={() => speech.speak(data.spoken_summary, language)}>
        <Volume2 size={16} />{t.read}</button>
      <button disabled={!speech.isSpeaking} onClick={speech.stop}><Square size={14} />{voice.stop}</button>
      <span role="status">{!speech.isSupported ? voice.unsupported
        : speech.error === 'remoteConsentRequired' ? voice.voiceUnavailable : voice[speech.error]}</span>
    </div>
    <ReportSheet data={data} includeIndex={includeIndex} />
  </>
}
