import { useLayoutEffect, useRef } from 'react'
import { apiClient } from '../../services/api'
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
  const current = useRef(null)
  useLayoutEffect(() => {
    current.current = data
    return () => { current.current = null }
  }, [data])
  async function authorized(action) {
    if (data.metadata.fictional) return action()
    try {
      const { data: context } = await apiClient.get('/api/v1/citizen-context')
      if (current.current !== data) return
      if (context.mode === data.metadata.citizen_mode && context.version === data.metadata.catalog_version) {
        return action()
      }
    } catch {
      // Clear the preview if its authority cannot be checked.
    }
    if (current.current === data) window.location.reload()
  }
  return <>
    <div className="case-tools">
      <button className="print-report" onClick={() => authorized(() => window.print())}><Printer size={16} />{t.print}</button>
      <button disabled={speech.isSpeaking || !speech.isSupported} onClick={() => authorized(() => speech.speak(data.spoken_summary, language))}>
        <Volume2 size={16} />{t.read}</button>
      <button disabled={!speech.isSpeaking} onClick={speech.stop}><Square size={14} />{voice.stop}</button>
      <span role="status">{!speech.isSupported ? voice.unsupported
        : speech.error === 'remoteConsentRequired' ? voice.voiceUnavailable : voice[speech.error]}</span>
    </div>
    <ReportSheet data={data} includeIndex={includeIndex} />
  </>
}
