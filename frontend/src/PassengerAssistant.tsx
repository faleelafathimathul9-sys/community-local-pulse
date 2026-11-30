
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Mic, MapPin, Bus, Languages, Volume2 } from 'lucide-react'
import { useSpeechSynthesis } from './hooks/useSpeechSynthesis'
import { useVoiceRecorder } from './hooks/useVoiceRecorder'
import { sendVoiceMessage } from './services/voiceService'
import './App.css'

const languageCodes: Record<string, 'en' | 'kn' | 'hi' | 'ml'> = {
  English: 'en',
  Kannada: 'kn',
  Hindi: 'hi',
  Malayalam: 'ml',
}

const speechLocales: Record<string, string> = {
  en: 'en-IN',
  kn: 'kn-IN',
  hi: 'hi-IN',
  ml: 'ml-IN',
}

function App() {
  const navigate = useNavigate()
  const [language, setLanguage] = useState('English')
  const [answer, setAnswer] = useState('')
  const [sessionId, setSessionId] = useState<string | undefined>()
  const [isProcessing, setIsProcessing] = useState(false)
  const [voiceError, setVoiceError] = useState('')

  const { speak, stopSpeaking } = useSpeechSynthesis()

  const {
    isRecording,
    startRecording,
    stopRecording,
    error: recorderError,
  } = useVoiceRecorder()

  const handleMicrophoneClick = async () => {
    setVoiceError('')
    stopSpeaking()

    if (!isRecording) {
      setAnswer('')
      await startRecording()
      return
    }

    try {
      setIsProcessing(true)

      const audioBlob = await stopRecording()

      if (!audioBlob || audioBlob.size === 0) {
        throw new Error('No audio was recorded. Please try again.')
      }

      const response = await sendVoiceMessage({
        audio: audioBlob,
        language: languageCodes[language],
        session_id: sessionId,
      })

      setAnswer(response.answer)
      setSessionId(response.session_id)

      if (response.audio_base64) {
        try {
          const audio = new Audio(
            `data:${response.audio_mime_type || 'audio/mpeg'};base64,${response.audio_base64}`
          )

          await audio.play()
        } catch {
          const locale =
            speechLocales[response.language] || speechLocales[languageCodes[language]]

          speak(response.answer, locale)
        }
      } else {
        const locale =
          speechLocales[response.language] || speechLocales[languageCodes[language]]

        speak(response.answer, locale)
      }
    } catch (err) {
      setVoiceError(
        err instanceof Error
          ? err.message
          : 'Unable to process your voice request.'
      )
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <main className="app">
      <header className="header">
        <div className="brand">
          <Bus size={30} />
          <div>
            <h1>Community Local Pulse</h1>
            <p>Public transport, made accessible</p>
          </div>
        </div>

        <div className="language">
        <button onClick={() => navigate('/conductor/login')}>
          Conductor Login
        </button>
          <Languages size={18} />
          <select
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
            disabled={isRecording || isProcessing}
          >
            <option>English</option>
            <option>Kannada</option>
            <option>Hindi</option>
            <option>Malayalam</option>
          </select>
        </div>
      </header>

      <section className="welcome">
        <p className="eyebrow">VOICE-FIRST BUS ASSISTANT</p>
        <h2>Where would you like to go?</h2>
        <p>Speak naturally and get public transport information.</p>

        <button
          className={`mic-button ${isRecording ? 'active' : ''}`}
          onClick={handleMicrophoneClick}
          disabled={isProcessing}
          aria-label={
            isRecording ? 'Stop recording' : 'Start recording'
          }
        >
          <Mic size={34} />
        </button>

        <p className="mic-label" aria-live="polite">
          {isRecording
            ? 'Recording... Tap to send your question'
            : isProcessing
              ? 'Processing your question...'
              : 'Tap the microphone and speak'}
        </p>

        {(recorderError || voiceError) && (
          <p className="speech-error" role="alert">
            {recorderError || voiceError}
          </p>
        )}

        {answer && (
          <div className="speech-result" aria-live="polite">
            <strong>Assistant response:</strong>
            <p>{answer}</p>
            <button onClick={stopSpeaking}>
              Stop browser speech
            </button>
          </div>
        )}

        <p className="voice-note">
          <Volume2 size={16} />
          Your assistant speaks its response and displays it on screen.
        </p>
      </section>

      <section className="information">
        <div className="section-heading">
          <h2>Bus information</h2>
          <span>Connecting to backend</span>
        </div>

        <div className="info-card">
          <Bus size={28} />
          <div>
            <h3>Bus status</h3>
            <p>Waiting for verified journey information.</p>
          </div>
        </div>

        <div className="info-card">
          <MapPin size={28} />
          <div>
            <h3>Live location</h3>
            <p>No live GPS location received yet.</p>
          </div>
        </div>
      </section>

      <footer>
        Community Local Pulse · Multilingual public transport assistant
      </footer>
    </main>
  )
}

export default App
