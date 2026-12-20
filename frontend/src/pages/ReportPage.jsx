import { ArrowUpRight, Download, FileText, ShieldCheck } from 'lucide-react'
import Button from '../components/common/Button'
import StatusBadge from '../components/common/StatusBadge'

function ReportPage({ t }) {
  const fields = [t.caseReference, t.selectedService, t.citizenInformation, t.assessment, t.checklist, t.evidence, t.recommendedAction, t.summary]
  return (
    <div className="page-wrap secondary-page">
      <div className="page-intro secondary-intro">
        <span className="eyebrow"><span className="eyebrow-line" />{t.reportEyebrow}</span>
        <div className="page-title-row"><div><h1>{t.reportTitle}</h1><p>{t.reportIntro}</p></div><Button className="download-button" icon={Download} disabled title={t.downloadDisabled}>{t.download}</Button></div>
      </div>
      <section className="panel report-sheet">
        <div className="report-sheet-header"><span className="report-symbol"><FileText size={20} aria-hidden="true" /></span><div><span className="section-kicker">JANSATHI AI · PROTOTYPE</span><h2>{t.noReport}</h2></div><StatusBadge>{t.notAssessed}</StatusBadge></div>
        <p className="report-empty-copy">{t.reportEmpty}</p>
        <div className="report-field-grid">
          {fields.map((field, index) => <div className="report-field" key={field}><span className="field-number">{String(index + 1).padStart(2, '0')}</span><span>{field}</span><span className="field-unavailable">—</span></div>)}
        </div>
        <div className="report-disclaimer"><ShieldCheck size={18} aria-hidden="true" /><div><strong>{t.disclaimer}</strong><p>{t.authorityDisclaimer}</p></div><ArrowUpRight size={16} aria-hidden="true" /></div>
      </section>
    </div>
  )
}

export default ReportPage
