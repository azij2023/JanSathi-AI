import { HandHeart } from 'lucide-react'
import { Link } from 'react-router-dom'
import Navigation from './Navigation'

function Header({ language, setLanguage, t }) {
  return (
    <header className="site-header">
      <Link className="brand" to="/" aria-label="JanSathi AI home">
        <span className="brand-mark"><HandHeart size={24} strokeWidth={1.8} aria-hidden="true" /></span>
        <span className="brand-copy">
          <span className="brand-name">JanSathi <span>AI</span></span>
          <span className="brand-tagline">{t.tagline}</span>
        </span>
      </Link>
      <Navigation t={t} />
      <div className="header-actions">
        <label className="sr-only" htmlFor="language-select">{t.languageNameLabel}</label>
        <select id="language-select" className="language-select" value={language} onChange={(event) => setLanguage(event.target.value)}>
          <option value="en">English</option>
          <option value="hi">हिन्दी</option>
          <option value="hinglish">Hinglish</option>
        </select>
        <span className="prototype-pill"><span aria-hidden="true" />{t.prototype}</span>
      </div>
    </header>
  )
}

export default Header
