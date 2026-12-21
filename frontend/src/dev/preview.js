export function previewEnabled(dev, location, key = 'documents') {
  return dev && ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)
    && new URLSearchParams(location.search).get(key) === 'fictional'
}

export function selectExample(examples, index) {
  const data = examples[index]
  return data?.fictional === true && data.basis === 'self_report' && data.readiness && data.items?.length
    ? data : null
}

export function formatIndicator(metric, labels) {
  if (!metric) return labels.notAssessed
  if (metric.status === 'not_applicable') return labels.na
  if (metric.unresolved) return labels.provisional + ' · ' + metric.numerator + '/' + metric.denominator
      + ' · ' + metric.unresolved + ' ' + labels.open
  if (metric.status !== 'assessed' || !Number.isFinite(metric.percentage)) return labels.notAssessed
  return metric.numerator + '/' + metric.denominator + ' · ' + Number(metric.percentage.toFixed(1)) + '%'
}
