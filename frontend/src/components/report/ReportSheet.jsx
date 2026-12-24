import { formatIndicator } from '../../dev/preview'
import { reportLabels } from '../../i18n/report'
import { reportPlan, value } from './plan'
import './report.css'

import ScholarshipCard from '../assistant/ScholarshipCard'

function Sources({ ids }) {
  return ids?.length ? <span className="references"> {ids.map(id =>
    <a key={id} href={'#' + id}>{'[' + id + ']'}</a>)}</span> : null
}

function Readiness({ t, data }) {
  const indicators = [
    [t.documentReady, data?.document_readiness, t.docsHint],
    [t.infoComplete, data?.information_completeness, t.factsHint],
    [t.completeness, data?.document_status_completeness, t.statusNote],
    [t.coverage, data?.evidence_coverage, t.sourcesHint],
  ]
  return <section aria-label={t.readinessTitle} className="measures">
    {indicators.map(([title, metric, hint]) => {
      const defined = metric?.status === 'assessed' && !metric.unresolved && Number.isFinite(metric.percentage)
      return <div key={title}>
        <div className="measure-line"><strong>{title}</strong><b>{formatIndicator(metric, t)}</b></div>
        {defined ? <div className="track" role="progressbar" aria-label={title} aria-valuenow={metric.percentage}>
          <span style={{ width: metric.percentage + '%' }} /></div> : <div className="track undefined" aria-hidden="true" />}
        <small>{metric?.unresolved ? t.awaiting : hint}</small>
      </div>
    })}
  </section>
}

function CitizenInformation({ t, data }) {
  return <section><h2>{t.citizenInformation}</h2>
    {data.citizen_information.length ? <dl className="case-facts">{data.citizen_information.map(f =>
      <div key={f.field}><dt>{f.label}</dt><dd><b>{value(t, f.field, f.value)}
        {f.proposed != null && ' / ' + value(t, f.field, f.proposed)}</b>
        <small>{t[f.status]}
          {!data.metadata.fictional && f.pending && ' · ' + t.pendingCheck}
          {!data.metadata.fictional && f.corrected && ' · ' + t.correctedValue}{f.approximate && f.status !== 'approximate' && ' · ' + t.approximate}</small></dd></div>)}</dl>
      : <p>{t.noCollected}</p>}
    {data.observations.map(o => <p key={o.name}>{o.name} · {t[o.citizen_reported_status]}
      {o.conflicting_status && ' / ' + t[o.conflicting_status] + ' · ' + t.conflicting}</p>)}
  </section>
}

function Requirements({ t, rows }) {
  return <section><h2>{t.assessment}</h2>
    {!rows.length ? <p>{t.notAssessed}</p> : <table><thead><tr>
      <th>{t.condition}</th><th>{t.value}</th><th>{t.result}</th>
    </tr></thead><tbody>{rows.map(r =>
      <tr key={r.requirement_id}><td><strong>{r.name}</strong><small>{r.condition}</small></td>
        <td>{value(t, r.field, r.citizen_value)}
          {r.normalized_value != null && Number(r.normalized_value) !== Number(r.citizen_value)
            && <small>→ {value(t, r.field, r.normalized_value)} · {t.annual}</small>}</td>
        <td>{r.explanation}<Sources ids={r.sources} /></td></tr>)}</tbody></table>}
  </section>
}

function Action({ action }) {
  return <>{action.label}<Sources ids={action.sources} /></>
}

function Checklist({ t, rows, title }) {
  return <section className="proofs"><h2>{title}</h2>
    {!rows.length ? <p>{t.notAssessed}</p> : <table><thead><tr>
      <th>{t.proof}</th><th>{t.self_reported}</th><th>{t.result} / {t.nextAction}</th>
    </tr></thead><tbody>{rows.map(d =>
      <tr key={d.obligation_id}>
        <td><strong>{d.name}</strong><Sources ids={d.sources} /><small>{d.reason}</small></td>
        <td><span className={d.citizen_reported_status === 'available' && !d.conflicting_status ? 'reported available' : 'reported'}>{t[d.citizen_reported_status]}</span>{d.conflicting_status && <small>{t.conflicting} · {t[d.conflicting_status]}</small>}</td>
        <td><strong className={d.fulfilment_status.startsWith('SATISFIED') ? 'covered' : ''}>
          {t[d.fulfilment_status] || t[d.fulfilment_status.toLowerCase()]}</strong>
          {d.alternatives.map(a => <small key={a.document_id}>
            {a.document_id === d.accepted_alternative_id ? t.accepted : a.human_review_required ? t.HUMAN_REVIEW
              : a.applicability_status === 'TRUE' ? t.alternative : t.CLARIFICATION_REQUIRED}
            {' · '}{a.name} · {t[a.citizen_reported_status]}<Sources ids={a.sources} /></small>)}
          {d.recommended_action && <small><Action action={d.recommended_action} /></small>}
        </td>
      </tr>)}</tbody></table>}
  </section>
}

function Preparation({ data, t, steps }) {
  const { mock_application: mock, referral } = data
  return <>
    {mock && <section className="mock">
      <h2>{mock.heading}</h2>
      <p>{mock.service_name}<Sources ids={mock.sources} /></p>
      <dl>{data.citizen_information.filter(f => Object.hasOwn(mock.fields, f.field)).map(f =>
        <div key={f.field}><dt>{f.label}</dt><dd>{value(t, f.field, mock.fields[f.field])}</dd></div>)}</dl>
      <small>{t.documentReady} · {formatIndicator(data.readiness.document_readiness, t)} · {t.self_reported}</small>
      <strong>{mock.warning}</strong>
    </section>}
    {referral && <section><h2>{t.review}</h2>
      <p>{referral.reasons.join(' · ')}<Sources ids={referral.sources} /></p><p>{referral.limitation}</p></section>}
    <section className="next-steps" id="steps"><h2>{t.steps}</h2>
      <ol>{steps.map((step, i) => <li key={i}><b aria-hidden="true">{i + 1}</b><span>
        <Action action={step} /></span></li>)}</ol>
    </section>
  </>
}

function EvidenceIndex({ data, t }) {
  const sections = [
    [t.assessment, data.requirements.map(r => [r.name, r.explanation, r.sources])],
    [t.checklist, data.checklist.map(d => [d.name, d.reason, d.sources])],
    [t.nextAction, [data.primary_action, ...data.remaining_actions].map(a => [a.label, t.nextAction, a.sources])],
  ]
  return <section className="new-page evidence-index" id="index">
    <h2>{t.indexTitle}</h2>
    {sections.map(([heading, rows]) => rows.length > 0 && <section key={heading}><h3>{heading}</h3>
      <table><thead><tr><th>{t.value}</th><th>{t.sources}</th><th>{t.evidence}</th></tr></thead>
        <tbody>{rows.map(([label, detail, refs], i) => <tr key={i}>
          <td><strong>{label}</strong><small>{detail}</small></td><td><Sources ids={refs} /></td>
          <td>{data.evidence.filter(s => refs.includes(s.reference)).map(s =>
            <small key={s.reference}>{t.page} {s.page_number} · § {s.section_id}</small>)}</td>
        </tr>)}</tbody></table>
    </section>)}
  </section>
}

function Evidence({ evidence, t }) {
  return <section className="case-evidence new-page" id="sources"><h2>{t.evidence} · {t.original}</h2>
    {evidence.map(s => <article id={s.reference} key={s.reference} lang={s.language}>
      <h3>[{s.reference}] {s.document_title}</h3>
      <small>§ {s.section_id} · {t.page} {s.page_number} · v{s.document_version} · {s.language.toUpperCase()}</small>
      <blockquote>{s.original_text}</blockquote>
    </article>)}</section>
}

export default function ReportSheet({ data, includeIndex = false }) {
  const m = data.metadata
  const lang = m.preferred_language
  const t = reportLabels(lang)
  const date = new Date(m.generated_at).toLocaleString(lang === 'hi' ? 'hi-IN' : 'en-IN',
    { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' })
  const { summary, steps } = reportPlan(data, t)
  const optional = data.checklist.filter(i => !i.mandatory)
  return <article className={typeof CSSMarginRule === 'undefined' ? 'case-sheet' : 'case-sheet has-margin-boxes'} lang={lang === 'hi' ? 'hi' : 'en'}>
    <style media="print">{`@page {
      @top-center {
        content: ${JSON.stringify((m.warning || 'JanSathi AI') + '   ·   ' + m.case_reference)};
        color: #833a0b; font: bold 8.5pt "Segoe UI", "Nirmala UI", sans-serif;
        border-bottom: 1pt solid #833a0b; margin: 5mm 0;
      }
      @bottom-left {
        content: ${JSON.stringify(data.authority_disclaimer)};
        color: #102a43; font: 8.25pt "Segoe UI", "Nirmala UI", sans-serif;
        border-top: .5pt solid #718799; margin: 3mm 0; width: 159mm; text-wrap: balance;
      }
      @bottom-right {
        content: ${JSON.stringify(t.page + ' ')} counter(page) " / " counter(pages);
        color: #102a43; font: bold 9pt "Segoe UI", "Nirmala UI", sans-serif;
        border-top: .5pt solid #718799; margin: 3mm 0; width: 21mm;
      }
    }`}</style>
    <div className="case-banner">{m.warning || 'JanSathi AI'}<span>{m.case_reference}</span></div>
    <header id="overview"><p className="case-brand">JanSathi AI · {t.caseReference} {m.case_reference}</p>
      <h1>{t.reportTitle}{m.assessment_status === 'provisional' && ' · ' + t.provisional}</h1>
      <strong>{m.service_name || t.preparation}</strong><Sources ids={m.service_sources} />
      <small>{date} IST · {t.revision} {m.report_revision}{m.knowledge_version && ' · ' + m.knowledge_pack_id + ' v' + m.knowledge_version}</small>
    </header>
    {!data.public_scholarship && <section className="case-next" aria-label={t.recommendedAction}>
      <strong>{summary.title}</strong>
      <p>{summary.detail}<Sources ids={summary.sources} /></p>
    </section>}
    {!data.public_scholarship && !m.fictional && <p>{t.personalNote}</p>}
    <Readiness data={data.readiness} t={t} />
    <CitizenInformation data={data} t={t} />
    <ScholarshipCard data={data.public_scholarship} language={lang} />
    {!data.public_scholarship && <Requirements rows={data.requirements} t={t} />}
    {!data.public_scholarship && <div id="checklist" className={data.checklist.length ? 'new-page' : ''}>
      <Checklist rows={data.checklist.filter(i => i.mandatory)} t={t} title={t.checklist} />
      {!!optional.length && <Checklist rows={optional} t={t} title={t.optional} />}
      {!!data.applicable_exceptions.length && <section><h2>{t.exception}</h2>
        {data.applicable_exceptions.map(e => <p key={e.exception_id}>{e.explanation}<Sources ids={e.sources} /></p>)}</section>}
      <Preparation data={data} t={t} steps={steps} />
    </div>}
    {!!data.evidence.length && <Evidence evidence={data.evidence} t={t} />}
    {includeIndex && !!data.evidence.length && <EvidenceIndex data={data} t={t} />}
    <nav className="case-links" aria-label={t.navigation}>
      <a href="#overview">{t.overview}</a>
      {!!data.checklist.length && <a href="#checklist">{t.proofs}</a>}
      {!data.public_scholarship && <a href="#steps">{t.steps}</a>}
      {!!data.evidence.length && <a href="#sources">{t.sources}</a>}
      {includeIndex && !!data.evidence.length && <a href="#index">{t.indexTitle}</a>}
    </nav>
    <footer>{data.authority_disclaimer}</footer>
  </article>
}
