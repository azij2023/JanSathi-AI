import { CheckCircle2, CircleHelp, FileCheck2, Info, Layers3 } from 'lucide-react'
import StatusBadge from '../common/StatusBadge'
import NextActionCard from './NextActionCard'

function ReadinessPanel({ t }) {
  const measures = [
    { label: t.serviceStatus, Icon: CircleHelp },
    { label: t.infoComplete, Icon: Layers3 },
    { label: t.documentReady, Icon: FileCheck2 },
  ]

  return (
    <aside className="panel readiness-panel" aria-labelledby="readiness-heading">
      <div className="panel-heading">
        <div><span className="section-kicker">02 — OVERVIEW</span><h2 id="readiness-heading">{t.readinessTitle}</h2></div>
        <Info size={17} className="muted-icon" aria-hidden="true" />
      </div>
      <p className="panel-intro">{t.readinessIntro}</p>
      <div className="readiness-measures">
        {measures.map(({ label, Icon }) => (
          <div className="readiness-measure" key={label}>
            <span className="measure-icon"><Icon size={17} strokeWidth={1.8} aria-hidden="true" /></span>
            <span className="measure-label">{label}</span>
            <StatusBadge>{t.notAssessed}</StatusBadge>
          </div>
        ))}
      </div>
      <section className="readiness-empty" aria-labelledby="collected-heading">
        <h3 id="collected-heading"><CheckCircle2 size={16} aria-hidden="true" />{t.collectedTitle}</h3>
        <p>{t.noCollected}</p>
      </section>
      <section className="readiness-empty missing-documents" aria-labelledby="missing-heading">
        <h3 id="missing-heading"><FileCheck2 size={16} aria-hidden="true" />{t.missingTitle}</h3>
        <p>{t.noMissing}</p>
      </section>
      <NextActionCard t={t} />
    </aside>
  )
}

export default ReadinessPanel
