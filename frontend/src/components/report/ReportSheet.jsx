import { formatIndicator } from '../../dev/preview'
import { reportLabels } from '../../i18n/report'
import './report.css'

function Sources({ ids }) {
  return ids?.length ? <span className="references"> {ids.map(id => <a key={id} href={'#' + id}>[{id}]</a>)}</span> : null
}

function value(t, field, raw) {
  if (raw == null) return '—'
  if (field === 'income_amount') return '₹' + Number(raw).toLocaleString('en-IN', { maximumFractionDigits: 10 })
  if (field === 'marks_percentage') return raw + '%'
  if (field === 'education_level' && t.languageName === 'हिन्दी') return String(raw).replace(/^Class /, 'कक्षा ')
  return Object.hasOwn(t, raw) ? t[raw] : String(raw)
}

function Readiness({ t, data }) {
  const indicators = [
    [t.infoComplete, data?.information_completeness, t.factsHint],
    [t.documentReady, data?.document_readiness, t.docsHint],
    [t.coverage, data?.evidence_coverage, t.sourcesHint],
    [t.completeness, data?.document_status_completeness, t.statusHint],
  ]
  return <section><h2>{t.readinessTitle}</h2>
    <div className="measures">{indicators.map(([title, metric, hint]) =>
      <div key={title}><strong>{title}</strong><b>{formatIndicator(metric, t)}</b><small>{hint}</small></div>)}</div>
  </section>
}

function CitizenInformation({ t, data }) {
  return <section><h2>{t.citizenInformation}</h2>
    {data.citizen_information.length ? <dl className="case-facts">{data.citizen_information.map(f =>
      <div key={f.field}><dt>{f.label}</dt><dd><b>{value(t, f.field, f.value)}
        {f.proposed != null && ' / ' + value(t, f.field, f.proposed)}</b>
        <small>{t[f.status]}{f.approximate && f.status !== 'approximate' && ' · ' + t.approximate}</small></dd></div>)}</dl>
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
  return <section><h2>{title}</h2>
    {!rows.length ? <p>{t.notAssessed}</p> : <table><thead><tr>
      <th>{t.proof}</th><th>{t.self_reported}</th><th>{t.result} / {t.nextAction}</th>
    </tr></thead><tbody>{rows.map(d =>
      <tr key={d.obligation_id}>
        <td><strong>{d.name}</strong><Sources ids={d.sources} /><small>{d.reason}</small></td>
        <td>{t[d.citizen_reported_status]}{d.conflicting_status && <small>{t.conflicting} · {t[d.conflicting_status]}</small>}</td>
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

function Preparation({ data, t }) {
  const { mock_application: mock, referral } = data
  return <>
    {data.remaining_actions.length > 0 && <section><h2>{t.more}</h2>
      {data.remaining_actions.map((a, index) => <p key={index}>• <Action action={a} /></p>)}</section>}
    {mock && <section className="mock"><h2>{mock.heading}</h2><strong>{mock.warning}</strong>
      <p>{mock.service_name}<Sources ids={mock.sources} /></p>
      <p>{data.citizen_information.filter(f => Object.hasOwn(mock.fields, f.field))
        .map(f => f.label + ' · ' + value(t, f.field, mock.fields[f.field])).join('  /  ')}</p>
      <p>{data.checklist.filter(i => Object.hasOwn(mock.availability, i.document_id))
        .map(i => i.name + ' · ' + t[mock.availability[i.document_id]]).join('  /  ')}</p></section>}
    {referral && <section><h2>{t.review}</h2>
      <p>{referral.reasons.join(' · ')}<Sources ids={referral.sources} /></p><p>{referral.limitation}</p></section>}
  </>
}

function Evidence({ evidence, t }) {
  return <section className="case-evidence new-page"><h2>{t.evidence} · {t.original}</h2>
    {evidence.map(s => <article id={s.reference} key={s.reference} lang={s.language}>
      <h3>[{s.reference}] {s.document_title}</h3>
      <small>§ {s.section_id} · {t.page} {s.page_number} · v{s.document_version} · {s.language.toUpperCase()}</small>
      <blockquote>{s.original_text}</blockquote>
    </article>)}</section>
}

export default function ReportSheet({ data }) {
  const m = data.metadata
  const lang = m.preferred_language
  const t = reportLabels(lang)
  const date = new Date(m.generated_at).toLocaleString(lang === 'hi' ? 'hi-IN' : 'en-IN',
    { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' })
  const optional = data.checklist.filter(i => !i.mandatory)
  return <article className={typeof CSSMarginRule === 'undefined' ? 'case-sheet' : 'case-sheet has-margin-boxes'} lang={lang === 'hi' ? 'hi' : 'en'}>
    <style media="print">{`@page {
      @top-center {
        content: ${JSON.stringify((m.warning || 'JanSathi AI') + '   ·   ' + m.case_reference)};
        color: #833a0b; font: bold 8.5pt "Segoe UI", "Nirmala UI", sans-serif;
        border-bottom: 1pt solid #833a0b; margin: 5mm 0;
      }
      @bottom-center {
        content: ${JSON.stringify(data.authority_disclaimer)};
        color: #102a43; font: 8.5pt "Segoe UI", "Nirmala UI", sans-serif;
        border-top: .5pt solid #718799; margin: 3mm 0;
      }
    }`}</style>
    <div className="case-banner">{m.warning || 'JanSathi AI'}<span>{m.case_reference}</span></div>
    <header><p className="case-brand">JanSathi AI · {t.caseReference} {m.case_reference}</p>
      <h1>{t.reportTitle}{m.assessment_status === 'provisional' && ' · ' + t.provisional}</h1>
      <strong>{m.service_name || t.preparation}</strong><Sources ids={m.service_sources} />
      <small>{date} IST · {t.revision} {m.report_revision}{m.knowledge_version && ' · ' + m.knowledge_pack_id + ' v' + m.knowledge_version}</small>
    </header>
    <section className="case-next"><strong>{t.recommendedAction}</strong><p><Action action={data.primary_action} /></p>
      {data.limitation && <small>{data.limitation}</small>}</section>
    <Readiness data={data.readiness} t={t} />
    <CitizenInformation data={data} t={t} />
    <Requirements rows={data.requirements} t={t} />
    <div className={data.checklist.length ? 'new-page' : ''}>
      <Checklist rows={data.checklist.filter(i => i.mandatory)} t={t} title={t.checklist} />
      {!!optional.length && <Checklist rows={optional} t={t} title={t.optional} />}
      {!!data.applicable_exceptions.length && <section><h2>{t.exception}</h2>
        {data.applicable_exceptions.map(e => <p key={e.exception_id}>{e.explanation}<Sources ids={e.sources} /></p>)}</section>}
      <Preparation data={data} t={t} />
    </div>
    {!!data.evidence.length && <Evidence evidence={data.evidence} t={t} />}
    <footer>{data.authority_disclaimer}</footer>
  </article>
}
