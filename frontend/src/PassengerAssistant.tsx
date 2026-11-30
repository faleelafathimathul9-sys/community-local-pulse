import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Mic, MapPin, Bus, Languages, Volume2 } from 'lucide-react'
import { useSpeechSynthesis } from './hooks/useSpeechSynthesis'
import { useVoiceRecorder } from './hooks/useVoiceRecorder'
import api from './services/api'
import './App.css'

type Route = {
  id: number
  route_number: string
  source: string
  destination: string
}

type Stop = {
  id: number
  name: string
  latitude: number
  longitude: number
  stop_order: number
}

type JourneyProgress = {
  current_stop?: string | null
  next_stop?: string | null
  estimated_arrival_minutes?: number | null
  speed_kmh?: number | null
  remaining_stops?: number | null
  message?: string
}

type ActiveBus = {
  journey_id: number
  bus_number: string
  gps_status: string
  message: string
  location: {
    latitude?: number
    longitude?: number
    recorded_at?: string
    age_seconds?: number
    journey_progress?: JourneyProgress
  }
}

type PassengerInformation = {
  total_active_buses: number
  buses: ActiveBus[]
  message: string
}

type VoiceResponse = {
  answer: string
  session_id: string
  language: string
  audio_base64?: string
  audio_mime_type?: string
}

const languageCodes: Record<string, string> = {
  Automatic: 'auto',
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

const inputStyle = {
  padding: '12px',
  border: '1px solid #cbd5e1',
  borderRadius: '8px',
  fontSize: '16px',
  width: '100%',
  boxSizing: 'border-box' as const,
}

const buttonStyle = {
  padding: '10px 18px',
  borderRadius: '8px',
  border: 'none',
  background: '#087f8c',
  color: 'white',
  cursor: 'pointer',
  fontSize: '15px',
}

function App() {
  const navigate = useNavigate()

  const [language, setLanguage] = useState('Automatic')
  const [answer, setAnswer] = useState('')
  const [question, setQuestion] = useState('')
  const [sessionId, setSessionId] = useState<string>()
  const [isProcessing, setIsProcessing] = useState(false)
  const [voiceError, setVoiceError] = useState('')

  const [routes, setRoutes] = useState<Route[]>([])
  const [selectedRoute, setSelectedRoute] = useState('')
  const [stops, setStops] = useState<Stop[]>([])
  const [passengerInfo, setPassengerInfo] =
    useState<PassengerInformation | null>(null)

  const [backendStatus, setBackendStatus] =
    useState('Connecting to backend')

  const [trackingError, setTrackingError] = useState('')

  const speechRequest = useRef<AbortController | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  const { speak, stopSpeaking } = useSpeechSynthesis()

  const {
    isRecording,
    recordedAudio,
    startRecording,
    stopRecording,
    error: recorderError,
  } = useVoiceRecorder()

  // Load available routes and check backend connectivity.
  useEffect(() => {
    let cancelled = false

    const loadRoutes = async () => {
      try {
        await api.get('/api/status')

        const response = await api.get('/api/routes')
        const availableRoutes: Route[] =
          response.data.routes || []

        if (cancelled) return

        setBackendStatus('Backend connected')
        setRoutes(availableRoutes)

        setSelectedRoute(previous =>
          previous ||
          availableRoutes[0]?.route_number ||
          ''
        )
      } catch {
        if (!cancelled) {
          setBackendStatus('Backend unavailable')
        }
      }
    }

    void loadRoutes()

    const timer = window.setInterval(loadRoutes, 15000)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [])

  // Load stops whenever the selected route changes.
  useEffect(() => {
    const route = routes.find(
      item => item.route_number === selectedRoute
    )

    if (!route) return

    let cancelled = false

    api.get(`/api/routes/${route.id}/stops`)
      .then(response => {
        if (!cancelled) {
          setStops(response.data.stops || [])
        }
      })
      .catch(() => {
        if (!cancelled) setStops([])
      })

    return () => {
      cancelled = true
    }
  }, [selectedRoute, routes])

  // Refresh live passenger information every five seconds.
  useEffect(() => {
    if (!selectedRoute) return

    let cancelled = false
    let running = false

    const loadPassengerInformation = async () => {
      if (running) return

      running = true

      try {
        const response = await api.get(
          `/api/passenger/route/${encodeURIComponent(selectedRoute)}`
        )

        if (!cancelled) {
          setPassengerInfo(response.data)
          setTrackingError('')
        }
      } catch {
        if (!cancelled) {
          setPassengerInfo(null)
          setTrackingError(
            'Unable to retrieve live bus information.'
          )
        }
      } finally {
        running = false
      }
    }

    setPassengerInfo(null)
    setTrackingError('')

    void loadPassengerInformation()

    const timer = window.setInterval(
      loadPassengerInformation,
      5000
    )

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [selectedRoute])

  useEffect(() => {
    return () => {
      speechRequest.current?.abort()
      audioRef.current?.pause()
    }
  }, [])

  const stopAllAudio = () => {
    speechRequest.current?.abort()
    audioRef.current?.pause()
    audioRef.current = null
    stopSpeaking()
  }

  const displayResponse = async (
    response: VoiceResponse
  ) => {
    setAnswer(response.answer)
    setSessionId(response.session_id)

    const locale =
      speechLocales[response.language] || 'en-IN'
    if (speak(response.answer, locale)) {
      return
    }
    
    if (response.audio_base64) {
      try {
        const audio = new Audio(
          `data:${response.audio_mime_type || 'audio/mpeg'};base64,${response.audio_base64}`
        )

        audioRef.current = audio
        await audio.play()
      } catch {
        speak(response.answer, locale)
      }
    } else {
      const controller = new AbortController()
      speechRequest.current = controller
      void api.post('/api/voice/speak', {text: response.answer, language: response.language}, {responseType: 'blob', signal: controller.signal})
        .then(async result => {
          if (controller.signal.aborted) return
          const url = URL.createObjectURL(result.data)
          const audio = new Audio(url)
          audioRef.current = audio
          audio.onended = () => URL.revokeObjectURL(url)
          audio.onpause = () => URL.revokeObjectURL(url)
          try { await audio.play() } catch { URL.revokeObjectURL(url); if (!controller.signal.aborted) speak(response.answer, locale) }
        })
        .catch(() => { if (!controller.signal.aborted) speak(response.answer, locale) })
    }
  }

  const submittedAudio = useRef<Blob | null>(null)

  const handleMicrophoneClick = async () => {
    setVoiceError('')
    stopAllAudio()

    if (!isRecording) {
      setAnswer('')
      await startRecording()
      return
    }

    await stopRecording()
  }

  const submitAudio = async (audioBlob: Blob) => {
    try {
      setIsProcessing(true)

      if (!audioBlob || audioBlob.size === 0) {
        throw new Error(
          'No audio was recorded. Please try again.'
        )
      }

      const formData = new FormData()

      const extension = audioBlob.type.includes('mp4')
        ? 'm4a'
        : audioBlob.type.includes('ogg')
          ? 'ogg'
          : audioBlob.type.includes('wav')
            ? 'wav'
            : 'webm'

      formData.append(
        'audio',
        audioBlob,
        `recording.${extension}`
      )

      formData.append('speak', 'false')

      formData.append(
        'language',
        languageCodes[language]
      )

      if (sessionId) {
        formData.append('session_id', sessionId)
      }

      if (selectedRoute) {
        formData.append('route_number', selectedRoute)
      }

      const response = await api.post<VoiceResponse>(
        '/api/voice/audio',
        formData
      )

      await displayResponse(response.data)
    } catch (error) {
      setVoiceError(
        error instanceof Error
          ? error.message
          : 'Unable to process voice request.'
      )
    } finally {
      setIsProcessing(false)
    }
  }

  useEffect(() => {
    if (!recordedAudio || submittedAudio.current === recordedAudio) return
    submittedAudio.current = recordedAudio
    void submitAudio(recordedAudio)
  }, [recordedAudio])

  const handleTextQuestion = async () => {
    if (!question.trim() || isProcessing) return

    setVoiceError('')
    stopAllAudio()
    setIsProcessing(true)
    setAnswer('')

    try {
      const response = await api.post<VoiceResponse>(
        '/api/voice/query',
        {
          question: question.trim(),
          language: languageCodes[language],
          session_id: sessionId,
          route_number: selectedRoute || undefined,
          speak: false,
        }
      )

      await displayResponse(response.data)
      setQuestion('')
    } catch (error) {
      setVoiceError(
        error instanceof Error
          ? error.message
          : 'Unable to process text request.'
      )
    } finally {
      setIsProcessing(false)
    }
  }

  const resetConversation = async () => {
    stopAllAudio()

    if (sessionId) {
      try {
        await api.delete(
          `/api/voice/session/${sessionId}`
        )
      } catch {
        // A new session can still be started locally.
      }
    }

    setSessionId(undefined)
    setAnswer('')
    setQuestion('')
    setVoiceError('')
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
          <button
            onClick={() => navigate('/conductor/login')}
          >
            Conductor Login
          </button>

          <Languages size={18} />

          <select
            value={language}
            onChange={event =>
              setLanguage(event.target.value)
            }
            disabled={isRecording || isProcessing}
            aria-label="Assistant language"
          >
            {Object.keys(languageCodes).map(item => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
      </header>

      <section className="welcome">

        <p className="eyebrow">
          VOICE-FIRST BUS ASSISTANT
        </p>

        <h2>Where would you like to go?</h2>

        <p>
          Speak or type naturally to get public
          transport information.
        </p>

        <div
          style={{
            maxWidth: '550px',
            margin: '20px auto',
          }}
        >
          <label htmlFor="route-select">
            Select your bus route
          </label>

          <select
            id="route-select"
            style={inputStyle}
            value={selectedRoute}
            disabled={isRecording || isProcessing}
            onChange={event => {
              setSelectedRoute(event.target.value)
              setStops([])
              setPassengerInfo(null)
            }}
          >
            <option value="">Select route</option>

            {routes.map(route => (
              <option
                key={route.id}
                value={route.route_number}
              >
                {route.route_number} — {route.source}
                {' → '}
                {route.destination}
              </option>
            ))}
          </select>

          <small>
            Prototype demonstration route · Mangalore
          </small>
        </div>

        <button
          className={`mic-button ${
            isRecording ? 'active' : ''
          }`}
          onClick={handleMicrophoneClick}
          disabled={isProcessing}
          aria-label={
            isRecording
              ? 'Stop recording'
              : 'Start recording'
          }
        >
          <Mic size={34} />
        </button>

        <p className="mic-label" aria-live="polite">
          {isRecording
            ? 'Listening... Stops automatically, or tap to send'
            : isProcessing
              ? 'Processing your question...'
              : 'Tap the microphone and speak'}
        </p>

        <div
          style={{
            maxWidth: '550px',
            margin: '24px auto',
          }}
        >
          <form
            onSubmit={event => {
              event.preventDefault()
              void handleTextQuestion()
            }}
          >
            <input
              style={inputStyle}
              value={question}
              onChange={event =>
                setQuestion(event.target.value)
              }
              placeholder="Ask about bus stops, location or arrival time..."
              aria-label="Type your question"
              maxLength={2000}
              disabled={isProcessing || isRecording}
            />

            <div
              style={{
                display: 'flex',
                justifyContent: 'center',
                gap: '10px',
                flexWrap: 'wrap',
                marginTop: '12px',
              }}
            >
              <button
                type="submit"
                style={buttonStyle}
                disabled={
                  isProcessing ||
                  isRecording ||
                  !question.trim()
                }
              >
                Ask Assistant
              </button>

              <button
                type="button"
                style={buttonStyle}
                onClick={resetConversation}
                disabled={isProcessing || isRecording}
              >
                New Conversation
              </button>
            </div>
          </form>
        </div>

        {(recorderError || voiceError) && (
          <p className="speech-error" role="alert">
            {recorderError || voiceError}
          </p>
        )}

        {answer && (
          <div
            className="speech-result"
            aria-live="polite"
          >
            <strong>Assistant response:</strong>

            <p>{answer}</p>

            <button onClick={stopAllAudio}>
              Stop Audio
            </button>
          </div>
        )}

        <p className="voice-note">
          <Volume2 size={16} />
          Your assistant speaks its response and
          displays it on screen.
        </p>

      </section>

      <section className="information">

        <div className="section-heading">
          <h2>Bus information</h2>

          <span
            style={{
              background:
                backendStatus === 'Backend connected'
                  ? '#dcfce7'
                  : '#fef3c7',
              color:
                backendStatus === 'Backend connected'
                  ? '#166534'
                  : '#92400e',
            }}
          >
            {backendStatus}
          </span>
        </div>

        <div className="info-card">
          <Bus size={28} />

          <div>
            <h3>Bus status</h3>

            <p>
              {trackingError ||
                passengerInfo?.message ||
                'Loading bus information...'}
            </p>

            {passengerInfo && (
              <p>
                Active buses:{' '}
                {passengerInfo.total_active_buses}
              </p>
            )}
          </div>
        </div>

        {passengerInfo?.buses.map(bus => {
          const progress =
            bus.location?.journey_progress

          const latitude = bus.location?.latitude
          const longitude = bus.location?.longitude

          const hasLocation =
            typeof latitude === 'number' &&
            typeof longitude === 'number'

          const recent = bus.gps_status === 'Recent'

          return (
            <div
              key={bus.journey_id}
              className="info-card"
            >
              <MapPin size={28} />

              <div style={{ width: '100%' }}>

                <h3>Bus {bus.bus_number}</h3>

                <p>{bus.message}</p>

                <p>GPS status: {bus.gps_status}</p>

                {bus.location?.recorded_at && (
                  <p>
                    Last update:{' '}
                    {new Date(
                      bus.location?.recorded_at
                    ).toLocaleTimeString()}
                  </p>
                )}

                <p>
                  Current stop:{' '}
                  {recent
                    ? progress?.current_stop ||
                      'Not confirmed'
                    : 'Unavailable'}
                </p>

                <p>
                  Next stop:{' '}
                  {recent
                    ? progress?.next_stop ||
                      'Not confirmed'
                    : 'Unavailable'}
                </p>

                <p>
                  Estimated arrival:{' '}
                  {recent &&
                  progress?.estimated_arrival_minutes != null
                    ? `${progress.estimated_arrival_minutes} minutes`
                    : 'Not available yet'}
                </p>

                {recent &&
                  progress?.speed_kmh != null && (
                    <p>
                      Speed: {progress.speed_kmh} km/h
                    </p>
                  )}

                {progress?.message && (
                  <p>{progress.message}</p>
                )}

                {hasLocation && (
                  <div style={{ marginTop: '15px' }}>

                    <h3>
                      {recent
                        ? 'Recent bus location'
                        : 'Last known bus location'}
                    </h3>

                    <p>
                      Latitude: {latitude}
                      {' · '}
                      Longitude: {longitude}
                    </p>

                    <iframe
                      title={`Map of bus ${bus.bus_number}`}
                      width="100%"
                      height="280"
                      loading="lazy"
                      style={{
                        border: '0',
                        borderRadius: '12px',
                        marginTop: '10px',
                      }}
                      src={`https://www.openstreetmap.org/export/embed.html?bbox=${longitude - 0.008}%2C${latitude - 0.008}%2C${longitude + 0.008}%2C${latitude + 0.008}&layer=mapnik&marker=${latitude}%2C${longitude}`}
                    />

                    <a
                      href={`https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=16/${latitude}/${longitude}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open in OpenStreetMap
                    </a>

                  </div>
                )}

              </div>
            </div>
          )
        })}

        <div className="info-card">
          <MapPin size={28} />

          <div style={{ width: '100%' }}>

            <h3>Route and bus stops</h3>

            <p>
              {selectedRoute || 'Select a route'}
            </p>

            {stops.length === 0 ? (
              <p>No route stops loaded yet.</p>
            ) : (
              <ol
                style={{
                  paddingLeft: '22px',
                  lineHeight: '2',
                }}
              >
                {stops.map(stop => (
                  <li key={stop.id}>
                    {stop.name}
                  </li>
                ))}
              </ol>
            )}

            <small>
              Demonstration route data, not an
              official transport timetable.
            </small>

          </div>
        </div>

      </section>

      <footer>
        Community Local Pulse · Multilingual
        public transport assistant
      </footer>

    </main>
  )
}

export default App