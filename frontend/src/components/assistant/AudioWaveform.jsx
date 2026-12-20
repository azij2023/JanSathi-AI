const levels = [7, 12, 9, 17, 11, 22, 13, 18, 8, 15, 10, 20, 9, 16, 7, 12, 6]

function AudioWaveform() {
  return (
    <span className="waveform" aria-hidden="true">
      {levels.map((height, index) => <i key={`${height}-${index}`} style={{ '--bar-height': `${height}px` }} />)}
    </span>
  )
}

export default AudioWaveform
