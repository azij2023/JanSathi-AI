const copy = {
  en: ['Public scholarship information', 'Published conditions', 'Checks with the school', 'Fresh application documents',
    'Next action', ['Official guidelines', 'Application steps', 'Official portal', 'Official helpdesk']],
  hi: ['सार्वजनिक छात्रवृत्ति जानकारी', 'प्रकाशित शर्तें', 'स्कूल से पुष्टि', 'नए आवेदन के दस्तावेज़',
    'अगला कदम', ['आधिकारिक दिशानिर्देश', 'आवेदन के चरण', 'आधिकारिक पोर्टल', 'आधिकारिक सहायता']],
  hinglish: ['Public scholarship jaankari', 'Published conditions', 'School se check karein', 'Fresh application documents',
    'Agla kadam', ['Official guidelines', 'Application steps', 'Official portal', 'Official helpdesk']],
}

export default function ScholarshipCard({ data, language }) {
  if (!data) return null
  const [heading, comparisons, checks, documents, action, links] = copy[language] ?? copy.en
  const sections = [[comparisons, data.comparisons], [checks, data.checks], [documents, data.documents]]
  return <section className="scholarship-card" aria-label={heading} lang={language === 'hi' ? 'hi' : 'en'}>
    <h2>{heading}</h2>
    <h3>{data.scheme}</h3>
    <p>{data.authority} · {data.year} · {data.version}</p>
    <p>{data.status}</p>
    {sections.map(([title, rows]) => rows.length > 0 && <div key={title}>
      <h4>{title}</h4>
      <ul>{rows.map(row => <li key={row}>{row}</li>)}</ul>
    </div>)}
    <h4>{action}</h4>
    <p>{data.next_action}</p>
    <ul>
      {['guidelines', 'application', 'portal', 'help'].map((key, index) =>
        <li key={key}><a href={data.links[key]} target="_blank" rel="noreferrer">{links[index]}</a></li>)}
    </ul>
  </section>
}
