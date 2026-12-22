const labels = {
  en: {
    mic: 'Microphone language', auto: 'Automatic', reply: 'Assistant replies', follow: 'Follow interface',
    retry: 'Retry this recording in Hindi',
    review: 'Check the transcript before sending. Edit it or record again if needed.',
    unexpected_script: 'Unexpected writing system.', repetition: 'Repeated sounds or words.',
    weak_audio: 'Unclear speech.', uncertain_language: 'Language uncertain.',
  },
  hi: {
    mic: 'माइक्रोफ़ोन की भाषा', auto: 'स्वचालित', reply: 'जवाब की भाषा', follow: 'इंटरफ़ेस की भाषा',
    retry: 'इसी रिकॉर्डिंग को हिंदी में फिर आज़माएँ',
    review: 'भेजने से पहले संदेश जाँचें। ज़रूरत हो तो सुधारें या फिर रिकॉर्ड करें।',
    unexpected_script: 'अप्रत्याशित लिपि।', repetition: 'आवाज़ या शब्द दोहराए गए हैं।',
    weak_audio: 'आवाज़ स्पष्ट नहीं है।', uncertain_language: 'भाषा की पहचान अनिश्चित है।',
  },
  hinglish: {
    mic: 'Mic ki language', auto: 'Automatic', reply: 'Jawab ki language', follow: 'Interface ki language',
    retry: 'Isi recording ko Hindi mein retry karein',
    review: 'Bhejne se pehle text check karein. Zaroorat ho to edit ya record dobara karein.',
    unexpected_script: 'Script alag lag rahi hai.', repetition: 'Words repeat ho rahe hain.',
    weak_audio: 'Awaaz clear nahi hai.', uncertain_language: 'Language clear nahi hai.',
  },
}

export function RecognitionSettings({ language, settings, busy }) {
  const t = labels[language]
  return <div className="recognition-settings">
    <label>{t.mic}
      <select id="microphone-language" value={settings.mic} disabled={busy}
        onChange={event => settings.setMic(event.target.value)}>
        <option value="auto">{t.auto}</option>
        <option value="en">English</option>
        <option value="hi">Hindi · हिन्दी</option>
      </select>
    </label>
    <label>{t.reply}
      <select id="response-language" value={settings.reply} onChange={event => settings.setReply(event.target.value)}>
        <option value="follow">{t.follow}</option>
        <option value="en">English</option>
        <option value="hi">Hindi · हिन्दी</option>
        <option value="hinglish">Hinglish</option>
      </select>
    </label>
  </div>
}

export function RecognitionReview({ language, voice, pending }) {
  const data = voice.details
  if (!data) return null
  const t = labels[language]
  return <>
    {voice.transcript && data.reasons.length > 0 && <div className="voice-notice" role="alert">
      <strong>{data.reasons.map(code => t[code]).join(' ')}</strong> {t.review}
    </div>}
    {voice.canRetryHindi && !pending && <button type="button" className="speech-settings-button hindi-retry"
      onClick={voice.retryHindi}>{t.retry}</button>}
    {import.meta.env.DEV && ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname) &&
      <details className="recognition-details">
        <summary>{language === 'hi' ? 'आवाज़ की जाँच' : 'Speech diagnostics'}</summary>
        <dl lang="en">
          {Object.entries({
            'Selected at start': data.selected, 'API request': data.requested,
            'Whisper language': data.effective, 'Auto-detected': data.detected,
            'Task': data.task, 'Model': data.model, 'Decoder time': data.ms + ' ms',
            'Output script': data.script, 'Hindi retry': data.retry ? 'Used' : 'No',
            'Review flags': data.reasons.join(', '),
          }).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value || '—'}</dd></div>)}
        </dl>
      </details>}
  </>
}
