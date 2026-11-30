import { useEffect, useRef, useState } from 'react'
import { Bus, MapPin, LogOut, Play, Square } from 'lucide-react'
import api from './services/api'
import {
  getAuthSession,
  logoutConductor,
} from './services/authService'

interface Props {
  onLogout: () => void
}

interface Route {
  id: number
  route_number: string
  source: string
  destination: string
}

interface GPSReading {
  latitude: number
  longitude: number
  captured_at: string
}

function ConductorDashboard({ onLogout }: Props) {
  const session = getAuthSession()

  const [routes, setRoutes] = useState<Route[]>([])
  const [routeId, setRouteId] = useState('')
  const [busNumber, setBusNumber] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [gpsStatus, setGpsStatus] = useState('GPS not started')
  const [pendingCount, setPendingCount] = useState(0)
  const [online, setOnline] = useState(navigator.onLine)

  const journeyKey =
    `pulse-journey-${session?.conductor.employee_id}`

  const [journeyId, setJourneyId] = useState<number | null>(null)
  const [recovering, setRecovering] = useState(true)

  const token = session?.access_token
  const tokenRef = useRef(token)
  const syncing = useRef(false)
  const ending = useRef(false)
  const lastCapture = useRef(0)
  const refreshRequest = useRef<Promise<string> | null>(null)

  const queueKey =
    `pulse-gps-${session?.conductor.employee_id}-${journeyId}`

  const readQueue = (): GPSReading[] => {
    try {
      return JSON.parse(
        localStorage.getItem(queueKey) || '[]'
      )
    } catch {
      return []
    }
  }

  const saveQueue = (locations: GPSReading[]) => {
    localStorage.setItem(
      queueKey,
      JSON.stringify(locations)
    )
    setPendingCount(locations.length)
  }

  const errorMessage = (
    error: any,
    fallback: string
  ): string => {
    const detail = error.response?.data?.detail

    return typeof detail === 'string'
      ? detail
      : fallback
  }

  // Renew expired access tokens.
  const renewToken = async (): Promise<string> => {
    if (!refreshRequest.current) {
      refreshRequest.current = (async () => {
        const current = getAuthSession()

        if (!current?.refresh_token) {
          throw new Error('Please log in again.')
        }

        const response = await api.post(
          '/api/auth/refresh',
          {
            refresh_token: current.refresh_token,
          }
        )

        const newToken: string =
          response.data.access_token

        tokenRef.current = newToken

        return newToken
      })()
    }

    try {
      return await refreshRequest.current
    } finally {
      refreshRequest.current = null
    }
  }

  const authorizedPost = async (
    path: string,
    data: unknown
  ) => {
    try {
      return await api.post(path, data, {
        headers: {
          Authorization: `Bearer ${tokenRef.current}`,
        },
      })
    } catch (error: any) {
      if (error.response?.status !== 401) {
        throw error
      }

      const renewedToken = await renewToken()

      return api.post(path, data, {
        headers: {
          Authorization: `Bearer ${renewedToken}`,
        },
      })
    }
  }

  // Recover the authenticated conductor's active journey from the server.
  useEffect(() => {
    let cancelled = false
    const recover = async () => {
      try {
        let response
        try {
          response = await api.get('/api/journeys/mine', { headers: { Authorization: `Bearer ${tokenRef.current}` } })
        } catch (error: any) {
          if (error.response?.status !== 401) throw error
          const renewed = await renewToken()
          response = await api.get('/api/journeys/mine', { headers: { Authorization: `Bearer ${renewed}` } })
        }
        if (cancelled) return
        const active = response.data.journey
        if (active) {
          setJourneyId(active.journey_id)
          setBusNumber(active.bus_number)
          setRouteId(String(active.route_id))
          localStorage.setItem(journeyKey, String(active.journey_id))
        } else {
          localStorage.removeItem(journeyKey)
          setJourneyId(null)
        }
        setRecovering(false)
      } catch {
        if (!cancelled) setMessage('Unable to recover journey. Reconnect and reload this page.')
      }
    }
    if (token) void recover()
    return () => { cancelled = true }
  }, [token])

  // Load available routes.
  useEffect(() => {
    let cancelled = false

    api.get('/api/routes')
      .then(response => {
        if (cancelled) return

        const available: Route[] =
          response.data.routes || []

        setRoutes(available)

        if (available.length > 0) {
          setRouteId(previous => previous || String(available[0].id))
        }
      })
      .catch(() => {
        if (!cancelled) {
          setMessage('Unable to load available routes.')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  // Synchronize stored GPS readings in batches.
  const syncGPS = async (): Promise<boolean> => {
    if (!journeyId || !navigator.onLine) {
      return false
    }

    if (syncing.current) {
      return false
    }

    syncing.current = true

    try {
      while (true) {
        const queue = readQueue()

        if (queue.length === 0) {
          setPendingCount(0)
          return true
        }

        const batch = queue.slice(0, 100)

        setGpsStatus('Synchronizing GPS readings...')

        const result = await authorizedPost(
          `/api/gps/${journeyId}/sync`,
          {
            locations: batch,
          }
        )

        // Preserve readings captured during synchronization.
        const latestQueue = readQueue()

        saveQueue(
          latestQueue.slice(batch.length)
        )

        setGpsStatus(result.data.rejected ? `GPS sync: ${result.data.rejected} invalid readings discarded; waiting for fresh GPS.` : 'GPS synchronized successfully')
      }
    } catch (error: any) {
      setGpsStatus(
        errorMessage(
          error,
          'GPS saved locally. Synchronization will retry.'
        )
      )

      return false
    } finally {
      syncing.current = false
    }
  }

  // Monitor internet connectivity.
  useEffect(() => {
    const handleOnline = () => {
      setOnline(true)

      if (journeyId) {
        void syncGPS()
      }
    }

    const handleOffline = () => {
      setOnline(false)

      if (journeyId) {
        setGpsStatus(
          'Offline — GPS readings will be saved locally'
        )
      }
    }

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [journeyId])

  // Capture GPS while a journey is active.
  useEffect(() => {
    if (!journeyId || !token) return

    setPendingCount(readQueue().length)

    if (!navigator.geolocation) {
      setGpsStatus('Geolocation is not supported')
      return
    }

    lastCapture.current = 0

    setGpsStatus('Waiting for GPS permission...')

    const watchId = navigator.geolocation.watchPosition(
      position => {
        if (ending.current) return

        const now = Date.now()

        // Limit GPS capture to one reading every five seconds.
        if (now - lastCapture.current < 5000) {
          return
        }

        if (!Number.isFinite(position.coords.accuracy) || position.coords.accuracy > 500) {
          setGpsStatus('Waiting for accurate GPS (within 500 metres).')
          return
        }
        if (now - position.timestamp > 30000) {
          setGpsStatus('Waiting for a fresh GPS reading.')
          return
        }
        lastCapture.current = now

        const reading: GPSReading = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          captured_at: new Date(
            position.timestamp
          ).toISOString(),
        }

        try {
          const queue = readQueue()

          saveQueue([...queue, reading])

          if (navigator.onLine) {
            void syncGPS()
          } else {
            setGpsStatus(
              'Offline — GPS reading saved locally'
            )
          }
        } catch {
          setGpsStatus(
            'Unable to save GPS. Device storage may be full.'
          )
        }
      },

      error => {
        setGpsStatus(
          `GPS unavailable: ${error.message}`
        )
      },

      {
        enableHighAccuracy: true,
        maximumAge: 0,
        timeout: 20000,
      }
    )

    // Retry pending GPS uploads every ten seconds.
    const timer = window.setInterval(() => {
      if (
        navigator.onLine &&
        !ending.current &&
        readQueue().length > 0
      ) {
        void syncGPS()
      }
    }, 10000)

    if (navigator.onLine) {
      void syncGPS()
    }

    return () => {
      navigator.geolocation.clearWatch(watchId)
      window.clearInterval(timer)
    }
  }, [journeyId, token])

  const startJourney = async (
    event: React.FormEvent
  ) => {
    event.preventDefault()

    if (!routeId || !busNumber.trim()) {
      setMessage('Select a route and enter a bus number.')
      return
    }

    if (!navigator.onLine) {
      setMessage(
        'Internet connection is required to start a journey.'
      )
      return
    }

    setLoading(true)
    setMessage('')

    try {
      const response = await authorizedPost(
        '/api/journeys/start',
        {
          route_id: Number(routeId),
          bus_number: busNumber.trim(),
        }
      )

      const newJourneyId =
        response.data.journey_id

      localStorage.setItem(
        journeyKey,
        String(newJourneyId)
      )

      ending.current = false

      setJourneyId(newJourneyId)
      setMessage('Journey started successfully.')
    } catch (error: any) {
      setMessage(
        errorMessage(
          error,
          'Unable to start journey.'
        )
      )
    } finally {
      setLoading(false)
    }
  }

  const endJourney = async () => {
    if (!journeyId) return

    if (!navigator.onLine) {
      setMessage(
        'Reconnect to the internet before ending the journey.'
      )
      return
    }

    if (syncing.current) {
      setMessage(
        'GPS synchronization is running. Please try again shortly.'
      )
      return
    }

    setLoading(true)
    setMessage('')
    ending.current = true

    try {
      // Upload pending GPS before closing the journey.
      const synchronized = await syncGPS()

      if (!synchronized || readQueue().length > 0) {
        setMessage(
          'Pending GPS readings must synchronize before ending.'
        )
        return
      }

      await authorizedPost(
        `/api/journeys/${journeyId}/end`,
        {}
      )

      localStorage.removeItem(queueKey)
      localStorage.removeItem(journeyKey)

      setJourneyId(null)
      setPendingCount(0)
      setGpsStatus('GPS not started')
      setMessage('Journey ended successfully.')
    } catch (error: any) {
      setMessage(
        errorMessage(
          error,
          'Unable to end journey.'
        )
      )
    } finally {
      ending.current = false
      setLoading(false)
    }
  }

  const handleLogout = () => {
    if (journeyId) {
      setMessage(
        'Please end the active journey before logging out.'
      )
      return
    }

    logoutConductor()
    onLogout()
  }

  if (!session) {
    return (
      <p>Session not found. Please log in again.</p>
    )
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

        <h2>
          Welcome, {session.conductor.name}
        </h2>

        <p>
          Employee ID: {session.conductor.employee_id}
        </p>

        <p
          style={{
            color: online ? '#15803d' : '#b45309',
            fontWeight: 'bold',
          }}
        >
          {online
            ? 'Network available'
            : 'Offline mode active'}
        </p>

      </section>

      <section className="journey-card">

        <h2>Journey Management</h2>

        {!journeyId ? (
          <form onSubmit={startJourney}>

            <label htmlFor="routeId">
              Select Bus Route
            </label>

            <select
              id="routeId"
              value={routeId}
              onChange={event =>
                setRouteId(event.target.value)
              }
              required
              style={{
                width: '100%',
                padding: '12px',
                border: '1px solid #cbd5e1',
                borderRadius: '8px',
                fontSize: '16px',
              }}
            >
              <option value="">
                Select a route
              </option>

              {routes.map(route => (
                <option
                  key={route.id}
                  value={route.id}
                >
                  {route.route_number}
                  {' — '}
                  {route.source}
                  {' to '}
                  {route.destination}
                </option>
              ))}
            </select>

            <label htmlFor="busNumber">
              Bus Number
            </label>

            <input
              id="busNumber"
              value={busNumber}
              onChange={event =>
                setBusNumber(event.target.value)
              }
              placeholder="Example: BUS-001"
              maxLength={30}
              required
            />

            <button
              type="submit"
              disabled={loading || !online || recovering}
            >
              <Play size={17} />

              {loading
                ? 'Starting...'
                : 'Start Journey'}
            </button>

          </form>
        ) : (
          <div>

            <p>
              Active journey ID: {journeyId}
            </p>

            {busNumber && (
              <p>Bus: {busNumber}</p>
            )}

            <p style={{ color: '#15803d' }}>
              Journey is active
            </p>

            <button
              onClick={endJourney}
              disabled={loading || !online || recovering}
            >
              <Square size={17} />

              {loading
                ? 'Ending...'
                : 'End Journey'}
            </button>

          </div>
        )}

        {message && (
          <p role="status">{message}</p>
        )}

      </section>

      <section className="gps-card">

        <MapPin size={22} />

        <div>

          <h3>GPS Tracking</h3>

          <p aria-live="polite">
            {gpsStatus}
          </p>

          <small>
            GPS updates are collected while a journey
            is active and this dashboard is running.
          </small>

        </div>

      </section>

      <section
        className="journey-card"
        style={{ marginTop: '20px' }}
      >

        <h2>Offline GPS Synchronization</h2>

        <p>
          Connection: {online ? 'Online' : 'Offline'}
        </p>

        <p>
          Pending GPS readings: {pendingCount}
        </p>

        <p>
          {!journeyId
            ? 'Start a journey to enable GPS synchronization.'
            : pendingCount > 0
              ? 'GPS readings are stored on this device until uploaded.'
              : 'No pending GPS readings.'}
        </p>

        <button
          onClick={() => void syncGPS()}
          disabled={
            !journeyId ||
            !online ||
            pendingCount === 0 ||
            loading
          }
        >
          Synchronize Now
        </button>

        <small
          style={{
            display: 'block',
            marginTop: '12px',
          }}
        >
          Automatic synchronization resumes when
          internet connectivity returns.
        </small>

      </section>

      <section
        className="conductor-card"
        style={{ marginTop: '20px' }}
      >
        <h3>Safe Journey Operation</h3>

        <p>
          GPS sharing is managed by the authorized
          conductor. Drivers should not interact with
          the application while driving.
        </p>

        <small>
          Prototype demonstration system. Keep this
          dashboard open and location permission enabled.
        </small>
      </section>

    </main>
  )
}

export default ConductorDashboard