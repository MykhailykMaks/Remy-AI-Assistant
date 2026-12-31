// Read the recorder's input without routing microphone audio to the speakers.
export function watchVoice(stream: MediaStream, target: HTMLElement) {
  let context: AudioContext | undefined
  let frame = 0
  function close() {
    cancelAnimationFrame(frame)
    target.style.removeProperty('--voice')
    if (context && context.state !== 'closed') void context.close().catch(() => {})
  }

  try {
    const audio = context = new AudioContext()
    const analyser = audio.createAnalyser()
    analyser.fftSize = 1024
    audio.createMediaStreamSource(stream).connect(analyser)
    if (audio.state === 'suspended') void audio.resume().catch(() => {})
    const samples = new Float32Array(analyser.fftSize)
    let level = 0
    let last = performance.now()
    function update(now: number) {
      analyser.getFloatTimeDomainData(samples)
      let power = 0
      for (const sample of samples) power += sample * sample
      // Map -48 to -16 dBFS to 0..1. Fast attack, softer release between syllables.
      const db = 10 * Math.log10(power / samples.length + 1e-10)
      const next = Math.min(1, Math.max(0, (db + 48) / 32))
      const tau = next > level ? 38 : 155
      level += (next - level) * (1 - Math.exp(-Math.max(0, now - last) / tau))
      last = now
      target.style.setProperty('--voice', level.toFixed(3))
      frame = requestAnimationFrame(update)
    }
    frame = requestAnimationFrame(update)
  } catch {
    // Recording still works in webviews without Web Audio.
    close()
    return null
  }
  return close
}
