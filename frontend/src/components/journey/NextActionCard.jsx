import { ArrowRight } from 'lucide-react'

function NextActionCard({ t, action }) {
  return (
    <section className="next-action-card" aria-labelledby="next-action-heading">
      <span className="next-action-label">{t.nextAction}</span>
      <div className="next-action-main">
        <p id="next-action-heading">{action || t.nextActionText}</p>
        <span className="next-action-arrow" aria-hidden="true"><ArrowRight size={17} /></span>
      </div>
    </section>
  )
}

export default NextActionCard
