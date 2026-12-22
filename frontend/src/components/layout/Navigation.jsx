import { Activity, FileText, MessageSquareText } from 'lucide-react'
import { NavLink, useLocation } from 'react-router-dom'

function Navigation({ t }) {
  const demo = useLocation().pathname === '/demo'
  const items = demo ? [] : [
    { to: '/', label: t.navAssistant, Icon: MessageSquareText, end: true },
    { to: '/report', label: t.navReport, Icon: FileText },
    { to: '/evaluation', label: t.navEvaluation, Icon: Activity },
  ]

  return (
    <nav className="main-nav" aria-label="Main navigation">
      {items.map(({ to, label, Icon, end }) => (
        <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link${isActive ? ' is-active' : ''}`}>
          <Icon size={17} strokeWidth={1.9} aria-hidden="true" />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  )
}

export default Navigation
