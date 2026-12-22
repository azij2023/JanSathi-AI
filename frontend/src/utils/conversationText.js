// Only include text visible in this chat. Keep the demo disclaimer with copied messages.
export function conversationText(messages, t) {
  const lines = [`${t.assistantLabel}: ${t.welcome}`]
  if (t.warning) lines.unshift(t.warning)
  for (const { role, text } of messages) {
    const author = role === 'assistant' ? t.assistantLabel : t.youLabel
    lines.push(`${author}: ${text}`)
  }
  return lines.join('\n\n')
}
