const labels = {
  en: {
    display: 'Transcript display', original: 'Original transcript', both: 'Both',
    note: 'Roman Hindi shows pronunciation only. Check names and numbers. Only the editor text is sent.',
    silent: 'The recording is silent.', vad_rejected: 'The voice filter found no speech.',
    no_text: 'No words recognized.', low_volume: 'Low volume. Try speaking closer to the mic.',
    clipping: 'Loud audio may be distorted.',
    mic: 'Microphone language', auto: 'Automatic', reply: 'Assistant replies', follow: 'Follow interface',
    retry: 'Retry this recording in Hindi',
    review: 'Check the transcript before sending. Edit it or record again if needed.',
    unexpected_script: 'Unexpected script. If you spoke Hindi, try Hindi recognition on this recording.', repetition: 'Repeated sounds or words.',
    weak_audio: 'Unclear speech.', uncertain_language: 'Language uncertain.',
  },
  hi: {
    display: 'लिखावट', original: 'मूल पाठ', both: 'दोनों',
    note: 'रोमन हिंदी उच्चारण दिखाती है। नाम और अंक जाँचें। केवल संपादित पाठ भेजा जाएगा।',
    silent: 'रिकॉर्डिंग में आवाज़ नहीं है।', vad_rejected: 'फ़िल्टर को बोली नहीं मिली।',
    no_text: 'शब्द समझ नहीं आए।', low_volume: 'आवाज़ धीमी है। माइक के पास बोलें।',
    clipping: 'तेज़ आवाज़ से ध्वनि बिगड़ सकती है।',
    mic: 'माइक्रोफ़ोन की भाषा', auto: 'स्वचालित', reply: 'जवाब की भाषा', follow: 'इंटरफ़ेस की भाषा',
    retry: 'इसी रिकॉर्डिंग को हिंदी में फिर आज़माएँ',
    review: 'भेजने से पहले संदेश जाँचें। ज़रूरत हो तो सुधारें या फिर रिकॉर्ड करें।',
    unexpected_script: 'लिपि अलग है। हिंदी बोली है तो इसी रिकॉर्डिंग पर हिंदी फिर आज़माएँ।', repetition: 'आवाज़ या शब्द दोहराए गए हैं।',
    weak_audio: 'आवाज़ स्पष्ट नहीं है।', uncertain_language: 'भाषा की पहचान अनिश्चित है।',
  },
  hinglish: {
    display: 'Transcript ki script', original: 'Original transcript', both: 'Dono',
    note: 'Roman Hindi sirf uchcharan dikhati hai. Naam aur numbers check karein. Sirf editor ka text jayega.',
    silent: 'Recording silent hai.', vad_rejected: 'Filter ko speech nahi mili.',
    no_text: 'Shabd samajh nahi aaye.', low_volume: 'Awaaz dheemi hai. Mic ke paas bolein.',
    clipping: 'Tez awaaz se recording bigad sakti hai.',
    mic: 'Mic ki language', auto: 'Automatic', reply: 'Jawab ki language', follow: 'Interface ki language',
    retry: 'Isi recording ko Hindi mein retry karein',
    review: 'Bhejne se pehle text check karein. Zaroorat ho to edit ya record dobara karein.',
    unexpected_script: 'Script alag hai. Hindi boli thi to isi recording ko Hindi mein retry karein.', repetition: 'Words repeat ho rahe hain.',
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
        {import.meta.env.DEV && <option value="hinglish">Hinglish</option>}
        <option value="en">English</option>
        <option value="hi">Hindi · हिन्दी</option>
      </select>
    </label>
    <label>{t.display}
      <select id="transcript-display" value={settings.display} onChange={event => settings.setDisplay(event.target.value)}>
        <option value="original">{t.original}</option>
        <option value="roman">Roman Hindi</option>
        <option value="both">{t.both}</option>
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

export function RecognitionReview({ language, voice, pending, display }) {
  const data = voice.details
  if (!data) return voice.previousRaw ? <p>Previous raw recognition · {voice.previousRaw}</p> : null
  const t = labels[language]
  return <>
    <div className="voice-notice">Local · {data.model} · {data.requested} → {data.effective || 'unknown'} · {data.script} {data.fallbackReason}</div>
    {voice.previousRaw && <p>Previous raw recognition · {voice.previousRaw}</p>}
    {voice.transcript && <details><summary>Raw local recognition</summary>{voice.transcript}</details>}
    {data.requestedModel && data.requestedModel !== data.model &&
      <div className="voice-notice" role="status">{data.requestedModel} → {data.model}</div>}
    {voice.roman && display !== 'original' && <div className="transcript-reference">
      {display === 'both' && <p lang="hi">{voice.transcript}</p>}
      {t.note}
    </div>}
    {(t[data.outcome] || data.warnings?.length > 0) && <div className="voice-notice" role="status">
      {t[data.outcome]} {data.warnings?.map(code => t[code]).join(' ')}
    </div>}
    {voice.transcript && data.reasons.length > 0 && <div className="voice-notice" role="alert">
      <strong>{data.reasons.map(code => t[code]).join(' ')}</strong> {t.review}
    </div>}
    {voice.canRetryHindi && !pending && <button type="button" className="speech-settings-button hindi-retry"
      onClick={voice.retryHindi}>{t.retry}{data.retryModel && ' · '+data.retryModel}</button>}
    {import.meta.env.DEV && ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname) &&
      <details className="recognition-details">
        <summary>{language === 'hi' ? 'आवाज़ की जाँच' : 'Speech diagnostics'}</summary>
        <dl lang="en">
          {Object.entries({
            'Selected at start': data.selected, 'API request': data.requested,
            'Decoder language': data.effective, 'Auto-detected': data.detected,
            'Task': data.task, 'Model': data.model, 'Decoder time': data.ms + ' ms',
            'Load time': data.initializationMs == null ? undefined : data.initializationMs + ' ms',
            'Fallback': data.fallbackReason,
            'Output script': data.script, 'Hindi retry': data.retry ? 'Used' : 'No',
            'Review flags': data.reasons.join(', '),
            ...(data.signal && {
              Outcome: data.outcome, 'Retained speech window (s)': data.retained,
              ...data.capture, ...data.signal,
            }),
          }).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value === undefined || value === null || value === '' ? '—' : String(value)}</dd></div>)}
        </dl>
      </details>}
  </>
}
