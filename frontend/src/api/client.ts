import axios from 'axios'

export const api = axios.create({ baseURL: 'http://localhost:8000' })

export interface Training {
  id: number
  name: string | null
  started_at: string
  ended_at: string | null
  status: 'in_progress' | 'completed'
}

export interface TrainingStats {
  total: number
  avg_hr: number | null
  max_hr: number | null
  min_hr: number | null
  avg_rr: number | null
  hrv_rmssd: number | null
}

export interface Sample {
  id: number
  training_id: number
  timestamp: string
  heart_rate: number
  contact_detected: boolean
  rr_avg_ms: number | null
  rr_count: number
  rr_intervals_ms: string | null
}

export interface LiveHREvent {
  heart_rate: number
  contact_detected: boolean
  rr_avg_ms: number | null
  rr_intervals: number[]
  timestamp: string
  is_valid: boolean
}

export const trainingsApi = {
  list: (params?: { limit?: number; offset?: number }) =>
    api.get<Training[]>('/api/trainings', { params }),
  get: (id: number) => api.get<Training>(`/api/trainings/${id}`),
  stats: (id: number) => api.get<TrainingStats>(`/api/trainings/${id}/stats`),
  stop: (id: number) => api.post<Training>(`/api/trainings/${id}/stop`),
  delete: (id: number) => api.delete(`/api/trainings/${id}`),
  updateName: (id: number, name: string) =>
    api.patch<Training>(`/api/trainings/${id}`, { name }),
}

export const samplesApi = {
  list: (trainingId: number, limit = 1000) =>
    api.get<Sample[]>(`/api/trainings/${trainingId}/samples?limit=${limit}`),
}
