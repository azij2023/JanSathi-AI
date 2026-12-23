import { phrases } from '../../i18n/reportPlan.js'

// Presentation only. Keep the recommendation order, source links and counts from the case file.
export function value(t, field, raw) {
  if (raw == null) return '—'
  if (field === 'income_amount') return '₹' + Number(raw).toLocaleString('en-IN', { maximumFractionDigits: 10 })
  if (field === 'marks_percentage') return raw + '%'
  if (['education_level', 'previous_exam_level', 'previous_class', 'intended_education_level', 'completed_education_level'].includes(field) && t.languageName === 'हिन्दी') return String(raw).replace(/^Class /, 'कक्षा ')
  return Object.hasOwn(t, raw) ? t[raw] : String(raw)
}

export function sources(rows) {
  return [...new Set(rows.flatMap(row => row.sources))].sort((a, b) => Number(a.slice(1)) - Number(b.slice(1)))
}

export function reportPlan(data, t) {
  const { primary_action: primary, remaining_actions: rest, checklist, referral, citizen_information: facts } = data
  const lang = data.metadata.preferred_language
  const text = phrases[lang]
  const formatter = new Intl.ListFormat(lang === 'hi' ? 'hi' : 'en-IN')
  const join = names => lang === 'hinglish' ? names.join(' aur ') : formatter.format(names)
  const inline = label => lang === 'en' ? label.replace(/^[A-Z](?=[a-z])/, c => c.toLowerCase()) : label
  const names = rows => join(rows.map(row => inline(row.name)))
  const metric = data.readiness?.document_readiness
  const actions = [primary, ...rest]
  const groupable = ['missing', 'expired', 'pending']
  const steps = []
  const add = (label, rows) => steps.push({ label, sources: sources(rows) })
  const review = referral && text.review(join(referral.reasons.map(inline)))
  const summary = { title: primary.label, detail: data.limitation || review, sources: primary.sources }
  const waived = checklist.filter(d => d.fulfilment_status === 'EXEMPT')
  const unresolved = checklist.filter(d => d.mandatory && d.applicability_status === 'UNKNOWN')
  const reported = Object.fromEntries(facts.filter(f => f.value != null).map(f => [f.field, f.value]))
  const show = field => value(t, field, reported[field])
  const fields = keys => facts.filter(f => keys.includes(f.field) && f.value != null)
    .map(f => f.label + ' · ' + value(t, f.field, f.value)).join(', ')

  if (primary.code === 'prepare') {
    const reportedDocs = data.observations.map(o => o.name + ' · ' + t[o.citizen_reported_status])
    if (Object.keys(reported).length || reportedDocs.length) {
      summary.title = t.citizenInformation + ' · ' + Object.keys(reported).length + '   /   ' + t.proofs + ' · ' + reportedDocs.length
    }
    add(primary.label, [primary])
    if (Object.keys(reported).length) add(text.compare(fields(Object.keys(reported))), [])
    if (reportedDocs.length) add(text.compare(reportedDocs.join(', ')), [])
    return { summary, steps }
  }

  if (primary.code === 'summary' && metric?.status === 'assessed' && metric.denominator > 0) {
    const allDirect = data.readiness.mandatory_counts.SATISFIED_DIRECTLY === metric.denominator
    summary.title = waived.length ? text.exempt(names(waived))
      : allDirect ? text.complete(metric.denominator) : text.coverage(metric.numerator + '/' + metric.denominator)
    summary.detail = [primary.label + (lang === 'hi' ? '।' : '.'), review].filter(Boolean).join(' ')
    if (waived.length) {
      add(text.checkExemption(names(waived)), waived)
      add(text.waiver(metric.denominator), [primary])
      summary.detail = [text.waiver(metric.denominator), review].filter(Boolean).join(' ')
    } else {
      const student = ['education_level', 'student_status']
      const financial = ['marks_percentage', 'income_amount', 'income_period', 'income_owner']
      if (fields(student)) {
        const confirm = student.every(key => key in reported) ? text.confirm : text.compare
        add(confirm(student.filter(key => key in reported).map(show).join(' · ')),
          data.requirements.filter(r => student.includes(r.field)))
      }
      if (fields(financial)) {
        const annualFamily = financial.every(key => key in reported) &&
          reported.income_owner === 'family' && reported.income_period === 'annual' &&
          !facts.some(f => f.approximate || f.status === 'uncertain')
        add(annualFamily ? text.income(show('marks_percentage'), show('income_amount')) : text.compare(fields(financial)),
          data.requirements.filter(r => financial.includes(r.field)))
      }
    }
    if (!steps.length) add(primary.label, [primary])
  }

  for (let i = 0; i < actions.length; i++) {
    const a = actions[i]
    if (a === primary && a.code === 'summary' && steps.length) continue
    const group = [a]
    if (groupable.includes(a.code)) {
      while (actions[i + 1]?.code === a.code) group.push(actions[++i])
    }
    const docs = group.map(g => checklist.find(d => d.document_id === g.document_id)).filter(Boolean)
    let label = a.label
    if (docs.length === group.length && groupable.includes(a.code)) {
      label = text[a.code](names(docs))
      if (a === primary) {
        summary.title = label
        const issues = checklist.filter(d => d.mandatory && ['EXPIRED', 'PENDING'].includes(d.fulfilment_status)
          && !docs.includes(d))
        if (issues.length) summary.detail = issues.map(d => d.name + ' · ' + t[d.fulfilment_status.toLowerCase()]).join('  /  ')
        summary.sources = sources([...group, ...issues])
      }
    } else if (a.code === 'collect') {
      if (a.field === 'marks_percentage') label = text.marks
      if (a.field === 'student_status') label = text.enrollment
      if (a !== primary) {
        add(label, group)
        continue
      }
      const requested = actions.filter(g => g.code === 'collect')
      const missing = facts.filter(f => data.missing_information.includes(f.field) && requested.some(g => g.field === f.field))
      if (missing.length) summary.title = text.collect(join(missing.map(f =>
        inline(data.requirements.find(r => r.field === f.field)?.name || f.label))))
      if (unresolved.length) summary.detail = text.unresolved(names(unresolved))
      summary.sources = sources([...requested, ...unresolved])
    } else if (a.code === 'alternative') {
      const original = checklist.find(d => d.accepted_alternative_id === a.document_id)
      const alt = original?.alternatives.find(d => d.document_id === a.document_id)
      if (alt) {
        label = text.use(inline(alt.name))
        if (a === primary) {
          summary.title = label
          summary.detail = [text.replaces(inline(original.name)), review].filter(Boolean).join(' ')
        }
        add(label, group)
        add(text.substitute(inline(alt.name), inline(original.name)), [original, alt])
        continue
      }
    } else if (a.code === 'review' && a === primary && docs[0]?.human_review_required) {
      summary.detail = text.hold(inline(docs[0].name)) + ' ' + (referral?.limitation || '')
      const detail = fields(data.requirements.filter(r => r.exception_ids.some(id => docs[0].exception_ids.includes(id)))
        .map(r => r.field))
      if (detail) add(text.compare(detail), group)
    }
    add(label, group)
  }
  if (referral && summary.detail?.includes(review)) summary.sources = sources([summary, referral])
  if (steps.length < 3 && referral) add(review, [referral])
  if (steps.length < 3 && metric) add(text.check, [primary])
  return { summary, steps }
}
