export default function DocumentList({ data, language, t }) {
  const name = doc => doc?.document_name[language] || doc?.document_name.en
  return <>
    {[true, false].map(mandatory => {
      const rows = data.items.filter(i => i.mandatory === mandatory)
      return rows.length > 0 && <section key={String(mandatory)}>
        <h3>{mandatory ? t.checklist : t.optional}</h3>
        {rows.map(item => <article key={item.document_id}>
          <strong>{name(item)}</strong> · {t[item.citizen_reported_status]}
          {t[item.fulfilment_status] && <p>{t[item.fulfilment_status]}</p>}
          {item.alternatives.filter(a => a.applicability_status === 'TRUE' && !a.human_review_required)
            .map(a => <p key={a.document_id}>
              {a.document_id === item.accepted_alternative_id ? '✓ ' : ''}
              {t.alternative} · {name(a)} · {t[a.citizen_reported_status]}
            </p>)}
          <small>{item.supporting_source_ids.join(' · ')}</small>
        </article>)}
      </section>
    })}
    <details><summary>{t.evidence}</summary>
      {data.sources.map(s => <article key={s.source_id}>
        <strong>{s.source_id} · {s.document_title} · § {s.section_id} · p. {s.page_number}</strong>
        <p>{s.original_text}</p>
      </article>)}
    </details>
  </>
}
