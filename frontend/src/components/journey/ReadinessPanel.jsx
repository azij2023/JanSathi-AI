import { Link } from 'react-router-dom'
import { reportLabels } from '../../i18n/report'
import { value } from '../report/plan'
import { CheckCircle2, CircleHelp, FileCheck2, Info, Layers3 } from 'lucide-react'
import StatusBadge from '../common/StatusBadge'
import NextActionCard from './NextActionCard'
import DocumentList from './DocumentList'
import { formatIndicator } from '../../dev/preview'

function ReadinessPanel({ t, assessment, language, preparation, loading, error }) {
  const labels = reportLabels(language)
  const facts = preparation?.citizen_information.filter(f => f.value != null)
  const action = assessment?.primary_action
  const target = assessment?.items.flatMap(i => [i, ...i.alternatives])
    .find(i => i.document_id === action?.document_id)
  const actionText = action && [action.label[language], target?.document_name[language] || target?.document_name.en]
    .filter(Boolean).join(' · ')
  const measures = [
    { label: t.serviceStatus, Icon: CircleHelp, value: assessment?.service_id },
    { label: t.infoComplete, Icon: Layers3, value: formatIndicator(assessment?.readiness.information_completeness, t) },
    { label: t.documentReady, Icon: FileCheck2, value: formatIndicator(assessment?.readiness.document_readiness, t) },
  ]

  return (
    <aside className="panel readiness-panel" aria-labelledby="readiness-heading">
      <div className="panel-heading">
        <div><span className="section-kicker">02 — OVERVIEW</span><h2 id="readiness-heading">{t.readinessTitle}</h2></div>
        <Info size={17} className="muted-icon" aria-hidden="true" />
      </div>
      <p className="panel-intro">{t.readinessIntro}</p>
      <div className="readiness-measures">
        {measures.map(({ label, Icon, value }) => (
          <div className="readiness-measure" key={label}>
            <span className="measure-icon"><Icon size={17} strokeWidth={1.8} aria-hidden="true" /></span>
            <span className="measure-label">{label}</span>
            <StatusBadge>{value || t.notAssessed}</StatusBadge>
          </div>
        ))}
      </div>
      {assessment ? <DocumentList data={assessment} language={language} t={t} /> : <>
        <section className="readiness-empty" aria-labelledby="collected-heading">
          <h3 id="collected-heading"><CheckCircle2 size={16} aria-hidden="true" />{t.collectedTitle}</h3>
          {loading || error ? <p role="status">{error ? labels.failed : t.processingMessage}</p>
            : facts?.length ? <dl className="preparation-values">{facts.map(f =>
              <div key={f.field}><dt>{f.label}</dt><dd>
                {value(labels, f.field, f.value)}
                <small>{f.pending ? labels.pendingCheck : labels[f.status]}</small>
              </dd></div>)}</dl> : <p>{t.noCollected}</p>}
        </section>
        <section className="readiness-empty missing-documents" aria-labelledby="missing-heading">
          <h3 id="missing-heading"><FileCheck2 size={16} aria-hidden="true" />{t.missingTitle}</h3>
          <p>{t.noMissing}</p>
        </section>
      </>}
      {preparation || error ? <Link className="preparation-link" to="/report">
        <NextActionCard t={t} action={t.navReport} />
      </Link> : !loading && <NextActionCard t={t} action={actionText} />}
    </aside>
  )
}

export default ReadinessPanel
