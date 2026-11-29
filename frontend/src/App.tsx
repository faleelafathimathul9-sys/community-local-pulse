
import { useSpeechSynthesis } from './hooks/useSpeechSynthesis'
import { useState } from 'react'
import { Mic, MapPin, Bus, Languages, Volume2 } from 'lucide-react'
import { useSpeechRecognition } from './hooks/useSpeechRecognition'
import './App.css'

const languageCodes: Record<string, string> = {
  English: 'en-IN',
  Kannada: 'kn-IN',
  Hindi: 'hi-IN',
  Malayalam: 'ml-IN',
}

function App() {
  const { speak, stopSpeaking } = useSpeechSynthesis()
  const speakTestResponse = () => {
  const responses: Record<string, string> = {
    English: 'Hello! Welcome to Community Local Pulse. I can help you find your bus.',
    Kannada: 'ನಮಸ್ಕಾರ! ನಿಮ್ಮ ಬಸ್ ಹುಡುಕಲು ನಾನು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.',
    Hindi: 'नमस्ते! मैं आपकी बस ढूँढने में मदद कर सकता हूँ।',
    Malayalam: 'നമസ്കാരം! നിങ്ങളുടെ ബസ് കണ്ടെത്താൻ ഞാൻ സഹായിക്കാം.',
  }

  speak(responses[language] || responses.English, languageCodes[language])
 }

  const [language, setLanguage] = useState('English')

  const {
    isListening,
    transcript,
    error,
    startListening,
    stopListening,
  } = useSpeechRecognition()

  const handleMicrophoneClick = () => {
    if (isListening) {
      stopListening()
    } else {
      startListening(languageCodes[language])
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
          <Languages size={18} />
          <select
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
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
          className={`mic-button ${isListening ? 'active' : ''}`}
          onClick={handleMicrophoneClick}
          aria-label={isListening ? 'Stop listening' : 'Start listening'}
        >
          <Mic size={34} />
        </button>
        <button onClick={speakTestResponse}>
         Test Voice Response
        </button>

        <button onClick={stopSpeaking}>
         Stop Speaking
        </button>

        <p className="mic-label">
          {isListening ? 'Listening... Speak now' : 'Tap to start speaking'}
        </p>

        {transcript && (
          <div className="speech-result">
            <strong>You said:</strong>
            <p>{transcript}</p>
          </div>
        )}

        {error && (
          <p className="speech-error" role="alert">
            {error}
          </p>
        )}

        <p className="voice-note">
          <Volume2 size={16} />
          Speech recognition is enabled. Spoken bus responses are coming next.
        </p>
      </section>

      <section className="information">
        <div className="section-heading">
          <h2>Bus information</h2>
          <span>Backend connection pending</span>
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
