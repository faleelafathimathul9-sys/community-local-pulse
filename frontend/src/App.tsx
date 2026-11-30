
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import PassengerAssistant from './PassengerAssistant'
import ConductorLogin from './ConductorLogin'
import ConductorDashboard from './ConductorDashboard'
import { getAuthSession } from './services/authService'

function LoginPage() {
  const navigate = useNavigate()

  return getAuthSession()
    ? <Navigate to="/conductor/dashboard" replace />
    : <ConductorLogin
        onLogin={() => navigate('/conductor/dashboard')}
        onBack={() => navigate('/')}
      />
}

function DashboardPage() {
  const navigate = useNavigate()

  return getAuthSession()
    ? <ConductorDashboard onLogout={() => navigate('/conductor/login')} />
    : <Navigate to="/conductor/login" replace />
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<PassengerAssistant />} />
        <Route path="/conductor/login" element={<LoginPage />} />
        <Route path="/conductor/dashboard" element={<DashboardPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
