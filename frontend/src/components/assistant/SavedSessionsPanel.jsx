import { useEffect, useRef, useState } from 'react'
import { Bookmark, FolderOpen } from 'lucide-react'
import { useChat } from '../../hooks/useChat'
import { progressTranslations } from '../../i18n/progress'
import { listSessions } from '../../services/api'
import Button from '../common/Button'
import './progress.css'

export default function SavedSessionsPanel({ language, onSwitch }) {
  const { sessionId, saved, changeProgress, progressBusy, isProcessing, canRetry } = useChat()
  const [mode, setMode] = useState('')
  const [target, setTarget] = useState(null)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const dialog = useRef(null)
  const request = useRef(null)
  const t = progressTranslations[language]
  const date = value => new Date(value).toLocaleString(language === 'hi' ? 'hi-IN' : 'en-IN', {
    dateStyle: 'medium', timeStyle: 'short',
  })
  useEffect(() => () => request.current?.abort(), [])

  async function open(next) {
    setMode(next)
    setError('')
    setData(null)
    setNotice('')
    if (!dialog.current.open) dialog.current.showModal()
    const controller = new AbortController()
    request.current = controller
    try {
      const result = await listSessions(controller.signal)
      if (!controller.signal.aborted) setData(result)
    } catch (err) {
      if (err.kind !== 'cancelled') setError('error')
    }
  }

  function close() {
    request.current?.abort()
    dialog.current.close()
    setMode('')
    setTarget(null)
    setData(null)
    setError('')
  }

  async function perform() {
    setError('')
    try {
      if (!await changeProgress(mode, target?.session_id || sessionId)) return
      if (mode === 'resume' || (mode === 'delete' && target.session_id === sessionId)) onSwitch()
      setNotice(mode === 'save' ? 'saved' : mode === 'delete' ? 'deleted' : '')
      close()
    } catch (err) {
      if (err.kind !== 'cancelled') setError(err.status === 404 ? 'expired' : err.status === 409 ? 'stale' : 'error')
    }
  }

  return <div className="saved-progress">
    <div className="progress-actions">
      {!saved && <Button icon={Bookmark} disabled={!sessionId || canRetry || isProcessing || progressBusy}
        onClick={() => open('save')}>{t.save}</Button>}
      <Button icon={FolderOpen} disabled={isProcessing || progressBusy} onClick={() => open('list')}>{t.list}</Button>
    </div>
    <div className="progress-state" role="status">
      {notice && <strong>{t[notice]} · </strong>}
      {saved ? t.automatic + ' · ' + t.until + ' ' + date(saved.expiresAt) : t.temporary}
    </div>
    <dialog ref={dialog} aria-labelledby="progress-title" onCancel={e => { e.preventDefault(); if (!progressBusy) close() }}>
      <h2 id="progress-title">{t[mode]}</h2>
      {error && <p role="alert">{t[error]}</p>}
      {(!data && !error || progressBusy) && <p role="status">{t.busy}</p>}
      {data && !data.enabled && <p>{t.disabled}</p>}
      {data?.enabled && mode === 'save' && <>
        <p>{t.consent(data.retention_days)}</p>
        <p className="shared-warning">{t.warning}</p>
      </>}
      {data?.enabled && mode === 'list' && <>
        {!data.sessions.length && <p>{t.empty}</p>}
        {data.sessions.map(row => <article key={row.session_id}>
          <strong>{date(row.updated_at)} · {row.preferred_language.toUpperCase()}</strong>
          <p>{t.until} {date(row.expires_at)}</p>
          <div className="progress-actions">
            {['resume', 'delete'].map(action => <Button key={action} className={action}
              onClick={() => { setTarget(row); setMode(action) }}>{t[action]}</Button>)}
          </div>
        </article>)}
      </>}
      {target && <><strong>{date(target.updated_at)}</strong><p>{mode === 'delete' ? t.remove : t.replace}</p></>}
      <div className="progress-actions">
        {error && !data && <Button onClick={() => open(mode)}>{t.retry}</Button>}
        {data?.enabled && mode !== 'list' && <Button className={mode === 'delete' ? 'delete' : 'primary'}
          onClick={perform} disabled={progressBusy}>{mode === 'save' ? t.accept : t[mode]}</Button>}
        {mode === 'save' && <Button onClick={close} disabled={progressBusy}>{t.skip}</Button>}
        <Button onClick={close} disabled={progressBusy}>{mode === 'list' ? t.close : t.cancel}</Button>
      </div>
    </dialog>
  </div>
}
