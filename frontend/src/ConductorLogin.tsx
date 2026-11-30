
import { useState } from 'react'
import { Bus, Lock, User } from 'lucide-react'
import { loginConductor } from './services/authService'

interface Props {
  onLogin: () => void
  onBack: () => void
}

function ConductorLogin({ onLogin, onBack }: Props) {
  const [employeeId, setEmployeeId] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      await loginConductor(employeeId.trim(), password)
      onLogin()
    } catch (err: any) {
      const status = err.response?.status

      if (status === 401) {
        setError('Invalid employee ID or password.')
      } else if (status === 403) {
        setError('Your conductor account is not authorized.')
      } else if (status === 503) {
        setError('Authentication is not configured on the server.')
      } else {
        setError('Unable to connect. Please check the backend connection.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <Bus size={38} />
        <h1>Conductor Login</h1>
        <p>Sign in with your authorized employee account.</p>

        <label htmlFor="employeeId">Employee ID</label>
        <div className="auth-input">
          <User size={18} />
          <input
            id="employeeId"
            value={employeeId}
            onChange={(e) => setEmployeeId(e.target.value)}
            placeholder="Enter employee ID"
            required
            maxLength={100}
          />
        </div>

        <label htmlFor="password">Password</label>
        <div className="auth-input">
          <Lock size={18} />
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter password"
            required
            maxLength={128}
          />
        </div>

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button type="submit" disabled={loading}>
          {loading ? 'Signing in...' : 'Sign in'}
        </button>

        <button type="button" className="back-button" onClick={onBack}>
          Back to passenger assistant
        </button>
      </form>
    </main>
  )
}

export default ConductorLogin
