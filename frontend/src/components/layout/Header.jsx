import { CircleAlert, CircleCheck, HandHeart, LoaderCircle, RotateCw } from 'lucide-react'
import { Link } from 'react-router-dom'
import Navigation from './Navigation'

function Header({ language, setLanguage, languageOptions, backendStatus, onRetryConnection, t }) {
  const ConnectionIcon = backendStatus === 'connected'
    ? CircleCheck
    : backendStatus === 'unavailable'
      ? CircleAlert
      : LoaderCircle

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
          {languageOptions.map((option) => (
            <option key={option.id} value={option.id}>{option.display_name}</option>
          ))}
        </select>
        <button
          type="button"
          className={`connection-pill connection-${backendStatus}`}
          onClick={onRetryConnection}
          disabled={backendStatus !== 'unavailable'}
          aria-live="polite"
          title={backendStatus === 'unavailable' ? t.retryConnection : undefined}
        >
          <ConnectionIcon size={14} aria-hidden="true" />
          <span>
            {backendStatus === 'connected' && t.backendConnected}
            {backendStatus === 'unavailable' && t.backendUnavailable}
            {backendStatus === 'checking' && t.checkingBackend}
          </span>
          {backendStatus === 'unavailable' && <RotateCw size={12} aria-hidden="true" />}
        </button>
        <span className="prototype-pill"><span aria-hidden="true" />{t.prototype}</span>
      </div>
    </header>
  )
}

export default Header
