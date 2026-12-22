import { lazy, Suspense, useEffect, useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Header from './components/layout/Header'
import AssistantPage from './pages/AssistantPage'
import ReportPage from './pages/ReportPage'
import { ChatProvider } from './hooks/ChatProvider'
import { integrationTranslations, translations } from './i18n/translations'
import { checkHealth, getSupportedLanguages } from './services/api'

const EvaluationPage = import.meta.env.DEV && ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)
  ? lazy(() => import('./pages/EvaluationPage')) : null

const fallbackLanguages = [
  { id: 'en', display_name: 'English' },
  { id: 'hi', display_name: 'Hindi' },
  { id: 'hinglish', display_name: 'Hinglish' },
]

function App() {
  const [language, setLanguage] = useState('en')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [languageOptions, setLanguageOptions] = useState(fallbackLanguages)
  const [connectionAttempt, setConnectionAttempt] = useState(0)
  const t = { ...translations[language], ...integrationTranslations[language] }

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    checkHealth({ signal: controller.signal })
      .then(() => active && setBackendStatus('connected'))
      .catch((error) => {
        if (active && error.kind !== 'cancelled') setBackendStatus('unavailable')
      })

    getSupportedLanguages({ signal: controller.signal })
      .then((result) => active && setLanguageOptions(result.languages))
      .catch(() => active && setLanguageOptions(fallbackLanguages))

    return () => {
      active = false
      controller.abort()
    }
  }, [connectionAttempt])

  useEffect(() => {
    document.documentElement.lang = language === 'hi' ? 'hi' : 'en'
  }, [language])

  return (
    <ChatProvider onLanguageChange={setLanguage}>
      <BrowserRouter>
        <div className="app-shell">
          <Header
            language={language}
            setLanguage={setLanguage}
            languageOptions={languageOptions}
            backendStatus={backendStatus}
            onRetryConnection={() => {
              setBackendStatus('checking')
              setConnectionAttempt((attempt) => attempt + 1)
            }}
            t={t}
          />
          <main id="main-content" className="main-content">
            <Routes>
              <Route path="/" element={<AssistantPage language={language} t={t} />} />
              <Route path="/report" element={<ReportPage language={language} />} />
              <Route path="/evaluation" element={<Suspense fallback={<p role="status">Loading evaluation…</p>}>
                {EvaluationPage ? <EvaluationPage /> : <section className="page-wrap"><h1>{t.evaluationTitle}</h1><p>{t.notEvaluated}</p></section>}
              </Suspense>} />
            </Routes>
          </main>
          <footer className="site-footer">
            <span>{t.footer}</span><span className="footer-dot" aria-hidden="true" />
            <span>{t.prototypeNotice}</span>
          </footer>
        </div>
      </BrowserRouter>
    </ChatProvider>
  )
}

export default App
