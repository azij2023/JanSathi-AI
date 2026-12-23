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

function JourneyProgress({ t, preparing, field }) {
  const stages = preparing ? journeyStages.filter(s => ['understand', 'collect', 'review', 'report'].includes(s.id)) : journeyStages
  const current = !preparing ? 0 : field === 'actions' ? 3 : field === 'details' ? 2 : 1
  const stageLabels = {
    understand: t.stageUnderstand,
    identify: t.stageIdentify,
    collect: t.stageCollect,
    review: preparing ? t.reviewDetails : t.stageReview,
    documents: t.stageDocuments,
    report: t.stageReport,
  }

  return (
    <section className="panel journey-panel" aria-labelledby="journey-heading">
      <div className="panel-heading">
        <div><span className="section-kicker">01 — 0{stages.length}</span><h2 id="journey-heading">{t.journeyTitle}</h2></div>
        <span className="journey-icon" aria-hidden="true">↗</span>
      </div>
      <p className="panel-intro">{preparing ? t.preparationHint : t.journeyHint}</p>
      <ol className="journey-list">
        {stages.map((stage, index) => {
          const isCurrent = index === current
          const Icon = stageIcons[stage.icon]
          return (
            <li className={`journey-stage${isCurrent ? ' stage-current' : ''}`} key={stage.id} aria-current={isCurrent ? 'step' : undefined}>
              <span className="stage-marker" aria-hidden="true">{isCurrent ? <Icon size={15} /> : <span>{index + 1}</span>}</span>
              <span className="stage-label">{stageLabels[stage.id]}</span>
              <span className="sr-only">{isCurrent ? t.current : index < current ? t.completed : t.pending}</span>
              {index < stages.length - 1 && <span className="stage-connector" aria-hidden="true" />}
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
