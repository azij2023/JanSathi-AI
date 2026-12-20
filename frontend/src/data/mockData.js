export const journeyStages = [
  { id: 'understand', number: '01', icon: 'MessageCircle' },
  { id: 'identify', number: '02', icon: 'Search' },
  { id: 'collect', number: '03', icon: 'ListChecks' },
  { id: 'review', number: '04', icon: 'ClipboardCheck' },
  { id: 'documents', number: '05', icon: 'FolderOpen' },
  { id: 'report', number: '06', icon: 'FileText' },
]

export const evaluationSections = [
  ['testResults', 'Test case results'],
  ['intentAccuracy', 'Intent identification accuracy'],
  ['entityAccuracy', 'Entity extraction accuracy'],
  ['checklistAccuracy', 'Document checklist accuracy'],
  ['evidenceCoverage', 'Evidence coverage'],
  ['latency', 'Response latency'],
  ['tokens', 'API token usage'],
  ['cost', 'Operating cost'],
]
