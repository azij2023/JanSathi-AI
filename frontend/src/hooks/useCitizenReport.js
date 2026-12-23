import { useEffect, useState } from 'react'
import { getCaseReport } from '../services/api'

// Mount with reportKey so previous facts never appear under a different session or revision.
export function useCitizenReport(id, language) {
  const [result, setResult] = useState({})
  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    queueMicrotask(() => {
      if (controller.signal.aborted) return
      getCaseReport(id, language, controller.signal)
        .then(data => { if (!controller.signal.aborted) setResult({ data }) })
        .catch(() => { if (!controller.signal.aborted) setResult({ error: true }) })
    })
    return () => controller.abort()
  }, [id, language])
  return result
}
