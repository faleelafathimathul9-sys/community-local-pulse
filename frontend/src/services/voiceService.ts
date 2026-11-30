
import api from './api'

export interface VoiceResponse {
  answer: string
  language: string
  session_id: string
  audio_base64?: string | null
  audio_mime_type?: string | null
  speech_status?: string
  mode?: string
  model?: string
}

export interface VoiceRequest {
  audio: Blob
  language: 'auto' | 'en' | 'kn' | 'hi' | 'ml'
  session_id?: string
  route_number?: string
}

export const sendVoiceMessage = async (
  request: VoiceRequest
): Promise<VoiceResponse> => {
  const formData = new FormData()

  formData.append(
   'audio',
   request.audio,
   request.audio.type.includes('mp4') ? 'recording.m4a' : 'recording.webm'
 )
  formData.append('language', request.language)

  if (request.session_id) {
    formData.append('session_id', request.session_id)
  }

  if (request.route_number) {
    formData.append('route_number', request.route_number)
  }

  const response = await api.post<VoiceResponse>(
    '/api/voice/audio',
    formData
  )

  return response.data
}
