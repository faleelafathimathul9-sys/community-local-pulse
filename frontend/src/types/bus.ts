
export interface ActiveJourney {
  journey_id: number | string
  bus_number: string
  route_number: string
  source: string
  destination: string
  started_at: string
  is_active: boolean
}

export interface ActiveJourneysResponse {
  total_active_buses: number
  journeys: ActiveJourney[]
}
