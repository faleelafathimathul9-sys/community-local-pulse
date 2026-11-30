import { useEffect, useRef, useState } from 'react'

export const useVoiceRecorder = () => {
  const [isRecording, setIsRecording] = useState(false)
  const [recordedAudio, setRecordedAudio] = useState<Blob | null>(null)
  const [error, setError] = useState<string | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const stream = useRef<MediaStream | null>(null)
  const context = useRef<AudioContext | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const starting = useRef(false)
  const mounted = useRef(true)
  const cleanup = () => {
    window.clearInterval(timer.current)
    stream.current?.getTracks().forEach(t => t.stop())
    stream.current = null
    if (context.current) void context.current.close().catch(() => {})
    context.current = null
  }
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      if (recorder.current?.state === 'recording') recorder.current.stop()
      cleanup()
    }
  }, [])
  const stopRecording = async () => {
    if (recorder.current?.state === 'recording') recorder.current.stop()
    return null
  }
  const startRecording = async () => {
    if (starting.current || recorder.current) return
    starting.current = true
    setError(null)
    setRecordedAudio(null)
    try {
      const media = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}})
      if (!mounted.current) { media.getTracks().forEach(t => t.stop()); return }
      stream.current = media
      const r = new MediaRecorder(media, {audioBitsPerSecond: 48000})
      recorder.current = r
      const chunks: Blob[] = []
      r.ondataavailable = e => { if (e.data.size) chunks.push(e.data) }
      r.onstop = () => {
        cleanup()
        recorder.current = null
        if (!mounted.current) return
        setIsRecording(false)
        const blob = new Blob(chunks, {type: r.mimeType || 'audio/webm'})
        if (blob.size) setRecordedAudio(blob)
        else setError('No audio recorded. Please try again.')
      }
      r.start()
      setIsRecording(true)
      const start = performance.now()
      let lastVoice = start
      let heard = false
      let analyser: AnalyserNode | undefined
      try {
        const ctx = new AudioContext()
        context.current = ctx
        void ctx.resume().catch(() => {})
        analyser = ctx.createAnalyser()
        analyser.fftSize = 1024
        ctx.createMediaStreamSource(media).connect(analyser)
      } catch { /* Manual stop and time limit still work. */ }
      const samples = new Float32Array(1024)
      timer.current = window.setInterval(() => {
        if (r.state !== 'recording') return
        const now = performance.now()
        if (analyser) {
          analyser.getFloatTimeDomainData(samples)
          const rms = Math.sqrt(samples.reduce((sum, x) => sum + x*x, 0) / samples.length)
          if (rms > 0.018) { heard = true; lastVoice = now }
        }
        if ((heard && now - lastVoice >= 1800) || now - start >= 30000) r.stop()
      }, 100)
    } catch (e) {
      cleanup()
      recorder.current = null
      setIsRecording(false)
      setError(e instanceof Error ? e.message : 'Unable to access microphone.')
    } finally { starting.current = false }
  }
  return {isRecording, recordedAudio, startRecording, stopRecording, error}
}
