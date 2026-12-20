import { Activity, GitBranch, History, Gauge, ShieldCheck } from 'lucide-react'
import { evaluationSections } from '../data/mockData'
import StatusBadge from '../components/common/StatusBadge'

function EvaluationPage({ t }) {
  const icons = [Activity, Gauge, Gauge, ShieldCheck, ShieldCheck, Gauge, Activity, Activity]
  const labels = [t.evalTestResults, t.evalIntent, t.evalEntity, t.evalChecklist, t.evalEvidence, t.evalLatency, t.evalTokens, t.evalCost]
  return (
    <div className="page-wrap secondary-page evaluation-page">
      <div className="page-intro secondary-intro">
        <span className="eyebrow"><span className="eyebrow-line" />{t.evaluationEyebrow}</span>
        <div className="page-title-row"><div><h1>{t.evaluationTitle}</h1><p>{t.evaluationIntro}</p></div><StatusBadge tone="neutral" dot>{t.notEvaluated}</StatusBadge></div>
      </div>
      <section className="evaluation-section" aria-labelledby="evaluation-measures-heading">
        <div className="section-heading"><div><span className="section-kicker">01 — QUALITY</span><h2 id="evaluation-measures-heading">{t.evaluationResults}</h2></div><span className="section-note">{t.notEvaluated}</span></div>
        <div className="evaluation-grid">
          {evaluationSections.map(([key, fallback], index) => {
            const Icon = icons[index]
            return <article className="panel evaluation-card" key={key}><span className="evaluation-card-icon"><Icon size={18} aria-hidden="true" /></span><span className="evaluation-label">{labels[index] || fallback}</span><strong>{t.notEvaluated}</strong></article>
          })}
        </div>
      </section>
      <div className="evaluation-bottom-grid">
        <section className="panel evaluation-placeholder" aria-labelledby="graph-heading">
          <div className="panel-heading"><h2 id="graph-heading">{t.graphTitle}</h2><GitBranch size={17} aria-hidden="true" /></div>
          <div className="placeholder-visual" aria-hidden="true"><span /><span /><span /><i /><i /><i /></div>
          <h3>{t.graphEmpty}</h3><p>{t.graphHint}</p>
        </section>
        <section className="panel evaluation-placeholder" aria-labelledby="audit-heading">
          <div className="panel-heading"><h2 id="audit-heading">{t.auditTitle}</h2><History size={17} aria-hidden="true" /></div>
          <div className="audit-empty-mark" aria-hidden="true"><History size={23} /></div>
          <h3>{t.auditEmpty}</h3><p>{t.auditHint}</p>
        </section>
      </div>
    </div>
  )
}

export default EvaluationPage
