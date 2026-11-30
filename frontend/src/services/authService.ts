
import api from './api'

export interface Conductor {
  id: number
  name: string
  employee_id: string
}

export interface AuthResponse {
  message: string
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  refresh_expires_in: number
  conductor: Conductor
}

const STORAGE_KEY = 'community_local_pulse_auth'

export const loginConductor = async (
  employee_id: string,
  password: string
): Promise<AuthResponse> => {
  const response = await api.post<AuthResponse>(
    '/api/auth/login',
    { employee_id, password }
  )

  sessionStorage.setItem(
    STORAGE_KEY,
    JSON.stringify(response.data)
  )

  return response.data
}

export const getAuthSession = (): AuthResponse | null => {
  try {
    const session = sessionStorage.getItem(STORAGE_KEY)
    return session ? JSON.parse(session) as AuthResponse : null
  } catch {
    sessionStorage.removeItem(STORAGE_KEY)
    return null
  }
}

export const saveAccessToken = (access_token: string): void => {
  const session = getAuthSession()
  if (!session) return

  session.access_token = access_token

  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session))
}

export const logoutConductor = (): void => {
  sessionStorage.removeItem(STORAGE_KEY)
}
