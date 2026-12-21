const levels = [0.3, 0.52, 0.39, 0.75, 0.48, 1, 0.58, 0.82, 0.35, 0.66, 0.44, 0.9, 0.39, 0.72, 0.3, 0.52, 0.26]

function AudioWaveform({ active = false, level = 0 }) {
  return (
    <span className={`waveform${active ? ' is-active' : ''}`} aria-hidden="true">
      {levels.map((scale, index) => {
        const height = active ? Math.max(1, Math.round(22 * level * scale)) : 2
        return <i key={index} style={{ '--bar-height': `${height}px` }} />
      })}
    </span>
  )
}

export default AudioWaveform
