
import { useEffect, useState } from 'react'
import { Bus, MapPin, LogOut, Play, Square } from 'lucide-react'
import api from './services/api'
import {
  getAuthSession,
  logoutConductor,
} from './services/authService'

interface Props {
  onLogout: () => void
}

function ConductorDashboard({ onLogout }: Props) {
  const session = getAuthSession()
  const [routeId, setRouteId] = useState('')
  const [busNumber, setBusNumber] = useState('')
  const [journeyId, setJourneyId] = useState<number | null>(null)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [gpsStatus, setGpsStatus] = useState('GPS not started')

  const token = session?.access_token

  const authorizedApi = {
    headers: { Authorization: `Bearer ${token}` },
  }

  const handleSessionExpired = () => {
    logoutConductor()
    onLogout()
  }

  useEffect(() => {
    if (!journeyId || !token) return

    if (!navigator.geolocation) {
      setGpsStatus('Geolocation is not supported')
      return
    }

    const watchId = navigator.geolocation.watchPosition(
      async (position) => {
        try {
          await api.post(
            `/api/gps/${journeyId}/update`,
            {
              latitude: position.coords.latitude,
              longitude: position.coords.longitude,
              captured_at: new Date(position.timestamp).toISOString(),
            },
            authorizedApi
          )
          setGpsStatus('GPS location sent successfully')
        } catch (error: any) {
          if (error.response?.status === 401) {
            handleSessionExpired()
          } else {
            setGpsStatus('Unable to send GPS location')
          }
        }
      },
      () => setGpsStatus('Unable to access GPS. Check location permission.'),
      { enableHighAccuracy: true, maximumAge: 5000 }
    )

    return () => navigator.geolocation.clearWatch(watchId)
  }, [journeyId, token])

  const startJourney = async (event: React.FormEvent) => {
    event.preventDefault()
    setLoading(true)
    setMessage('')

    try {
      const response = await api.post(
        '/api/journeys/start',
        {
          route_id: Number(routeId),
          bus_number: busNumber.trim(),
        },
        authorizedApi
      )

      setJourneyId(response.data.journey_id)
      setMessage('Journey started successfully.')
    } catch (error: any) {
      if (error.response?.status === 401) {
        handleSessionExpired()
      } else {
        setMessage(error.response?.data?.detail || 'Unable to start journey.')
      }
    } finally {
      setLoading(false)
    }
  }

  const endJourney = async () => {
    if (!journeyId) return

    setLoading(true)
    setMessage('')

    try {
      await api.post(
        `/api/journeys/${journeyId}/end`,
        {},
        authorizedApi
      )

      setJourneyId(null)
      setGpsStatus('GPS not started')
      setMessage('Journey ended successfully.')
    } catch (error: any) {
      if (error.response?.status === 401) {
        handleSessionExpired()
      } else {
        setMessage(error.response?.data?.detail || 'Unable to end journey.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    logoutConductor()
    onLogout()
  }

  if (!session) {
    return <p>Session not found. Please log in again.</p>
  }

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <div>
          <Bus size={30} />
          <h1>Conductor Dashboard</h1>
        </div>
        <button onClick={handleLogout}>
          <LogOut size={17} /> Logout
        </button>
      </header>

      <section className="conductor-card">
        <h2>Welcome, {session.conductor.name}</h2>
        <p>Employee ID: {session.conductor.employee_id}</p>
      </section>

      <section className="journey-card">
        <h2>Journey Management</h2>

        {!journeyId ? (
          <form onSubmit={startJourney}>
            <label htmlFor="routeId">Route ID</label>
            <input
              id="routeId"
              type="number"
              min="1"
              value={routeId}
              onChange={(e) => setRouteId(e.target.value)}
              required
            />

            <label htmlFor="busNumber">Bus Number</label>
            <input
              id="busNumber"
              value={busNumber}
              onChange={(e) => setBusNumber(e.target.value)}
              maxLength={30}
              required
            />

            <button type="submit" disabled={loading}>
              <Play size={17} />
              {loading ? 'Starting...' : 'Start Journey'}
            </button>
          </form>
        ) : (
          <div>
            <p>Active journey ID: {journeyId}</p>
            <button onClick={endJourney} disabled={loading}>
              <Square size={17} />
              {loading ? 'Ending...' : 'End Journey'}
            </button>
          </div>
        )}

        {message && <p role="status">{message}</p>}
      </section>

      <section className="gps-card">
        <MapPin size={22} />
        <div>
          <h3>GPS Tracking</h3>
          <p aria-live="polite">{gpsStatus}</p>
          <small>GPS updates are sent while a journey is active.</small>
        </div>
      </section>
    </main>
  )
}

export default ConductorDashboard