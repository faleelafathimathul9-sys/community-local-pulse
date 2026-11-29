
import api from './api'
import type { ActiveJourneysResponse } from '../types/bus'
import type { GPSLocationResponse } from '../types/gps'

export const getActiveJourneys = async (): Promise<ActiveJourneysResponse> => {
  const response = await api.get<ActiveJourneysResponse>(
    '/api/journeys/active'
  )

  return response.data
}

export const getBusGPSLocation = async (
  journeyId: number | string
): Promise<GPSLocationResponse> => {
  const response = await api.get<GPSLocationResponse>(
    `/api/gps/${journeyId}/latest`
  )

  return response.data
}
