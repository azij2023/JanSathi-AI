export function reportKey(chat, language, refresh) {
  return [chat.sessionId, chat.workspaceKey, chat.saved?.revision, chat.messages.at(-1)?.id, language, refresh].join('/')
}
