import { ClipboardCheck, FileText, FolderOpen, ListChecks, MessageCircle, Search } from 'lucide-react'
import { journeyStages } from '../../data/mockData'

const stageIcons = {
  MessageCircle,
  Search,
  ListChecks,
  ClipboardCheck,
  FolderOpen,
  FileText,
}

function JourneyProgress({ t }) {
  const stageLabels = {
    understand: t.stageUnderstand,
    identify: t.stageIdentify,
    collect: t.stageCollect,
    review: t.stageReview,
    documents: t.stageDocuments,
    report: t.stageReport,
  }

  return (
    <section className="panel journey-panel" aria-labelledby="journey-heading">
      <div className="panel-heading">
        <div><span className="section-kicker">01 — 06</span><h2 id="journey-heading">{t.journeyTitle}</h2></div>
        <span className="journey-icon" aria-hidden="true">↗</span>
      </div>
      <p className="panel-intro">{t.journeyHint}</p>
      <ol className="journey-list">
        {journeyStages.map((stage, index) => {
          const isCurrent = index === 0
          const Icon = stageIcons[stage.icon]
          return (
            <li className={`journey-stage${isCurrent ? ' stage-current' : ''}`} key={stage.id} aria-current={isCurrent ? 'step' : undefined}>
              <span className="stage-marker" aria-hidden="true">{isCurrent ? <Icon size={15} /> : <span>{stage.number.slice(1)}</span>}</span>
              <span className="stage-label">{stageLabels[stage.id]}</span>
              <span className="sr-only">{isCurrent ? t.current : t.pending}</span>
              {index < journeyStages.length - 1 && <span className="stage-connector" aria-hidden="true" />}
            </li>
          )
        })}
      </ol>
      <div className="journey-legend" aria-label="Journey status legend">
        <span><i className="legend-dot legend-current" />{t.current}</span>
        <span><i className="legend-dot legend-pending" />{t.pending}</span>
      </div>
    </section>
  )
}

export default JourneyProgress
