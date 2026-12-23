// The browser holds the owner cookie. No identifier goes into URLs or local storage.
export function demoClient(api) {
  let session = null
  const post = async (path, body, signal) => (await api.post('/api/v1/demo/' + path, body, { signal, timeout: 90000 })).data
  const invalid = () => Object.assign(new Error('Demo unavailable'), { kind: 'invalid-response' })
  function validate(report, language) {
    if (report?.metadata?.fictional !== true || report.metadata.knowledge_mode !== 'demo'
      || !report.metadata.warning || report.metadata.preferred_language !== language
      || !Array.isArray(report.checklist) || !Array.isArray(report.evidence)) throw invalid()
  }
  return {
    async send({ message, language, selection }, { signal }) {
      if (!session) {
        const fresh = await post('start', {}, signal)
        if (!fresh?.session_id || signal.aborted) throw invalid()
        session = fresh.session_id
      }
      const reply = await post('chat', { session_id: session, message, language, ...(selection && { selection }) }, signal)
      if (reply?.session_id !== session || reply.language !== language || !reply.response
        || reply.journey?.knowledge_mode !== 'demo') throw invalid()
      validate(reply.journey.report, language)
      return reply
    },
    async report(language, revision, signal) {
      const report = await post('report', { session_id: session, language }, signal)
      validate(report, language)
      if (report.metadata.report_revision !== revision) throw invalid()
      return report
    },
    clear() {
      const id = session
      session = null
      if (id) void post('reset', { session_id: id }).catch(() => {}) // Abandoned sessions also expire.
    },
  }
}
