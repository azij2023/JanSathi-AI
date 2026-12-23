export function isCurrentQuestion(messages, message, revision, processing) {
  return !processing && message === messages.at(-1) && !!message?.expected?.options?.length &&
    message.expected.revision === revision
}
