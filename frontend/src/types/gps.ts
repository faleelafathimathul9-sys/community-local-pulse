
export interface BusGPSLocation {
  journey_id: number | string
  bus_number: string
  latitude: number
  longitude: number
  recorded_at: string
  age_seconds: number
  gps_status: 'Recent' | 'Stale' | 'Waiting for location updates' | 'Journey ended'
}

export interface GPSLocationResponse {
  gps_status: BusGPSLocation['gps_status']
  latitude?: number
  longitude?: number
  recorded_at?: string
  age_seconds?: number
  bus_number?: string
  journey_id?: number | string
}
