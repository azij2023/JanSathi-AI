function StatusBadge({ children, tone = 'neutral', dot = false }) {
  return (
    <span className={`status-badge status-${tone}`}>
      {dot && <span className="status-dot" aria-hidden="true" />}
      {children}
    </span>
  )
}

export default StatusBadge
