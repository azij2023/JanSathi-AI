import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

test('only reviewed structured rows are displayed with their own evidence', async () => {
  const vite = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
  try {
    const { default: Card } = await vite.ssrLoadModule('/src/components/assistant/ScholarshipCard.jsx')
    const view = data => renderToStaticMarkup(createElement(Card, { language: 'hi', data }))
    const card = { conditions: [{ display: '78%' }], items: [{ display: 'आय प्रमाण पत्र · नहीं है' }],
      checks: [], links: { guidelines: 'https://svmcm.wb.gov.in/page/about.php',
        application: 'https://svmcm.wb.gov.in/page/application_procedure.php' }, comparisons: ['obsolete'] }
    const html = view(card)
    assert.match(html, /78%/)
    assert.match(html, /नहीं है/)
    assert.match(html, /application_procedure.php/)
    assert.doesNotMatch(html, /obsolete/)
    assert.doesNotMatch(view({ ...card, conditions: [], items: [] }), /78%|नहीं है/)
    assert.equal(view(null), '')
  } finally {
    await vite.close()
  }
})
