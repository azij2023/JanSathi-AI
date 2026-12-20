function Button({ children, className = '', icon: Icon, type = 'button', ...props }) {
  return (
    <button type={type} className={`button ${className}`} {...props}>
      {Icon && <Icon size={17} strokeWidth={1.9} aria-hidden="true" />}
      <span>{children}</span>
    </button>
  )
}

export default Button
