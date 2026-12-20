import { useEffect, useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Header from './components/layout/Header'
import AssistantPage from './pages/AssistantPage'
import EvaluationPage from './pages/EvaluationPage'
import ReportPage from './pages/ReportPage'
import { translations } from './i18n/translations'

function App() {
  const [language, setLanguage] = useState('en')
  const t = translations[language]

  useEffect(() => {
    document.documentElement.lang = language === 'hi' ? 'hi' : 'en'
  }, [language])

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Header language={language} setLanguage={setLanguage} t={t} />
        <main id="main-content" className="main-content">
          <Routes>
            <Route path="/" element={<AssistantPage language={language} t={t} />} />
            <Route path="/report" element={<ReportPage t={t} />} />
            <Route path="/evaluation" element={<EvaluationPage t={t} />} />
          </Routes>
        </main>
        <footer className="site-footer">
          <span>{t.footer}</span><span className="footer-dot" aria-hidden="true" />
          <span>{t.prototypeNotice}</span>
        </footer>
      </div>
    </BrowserRouter>
  )
}

export default App
