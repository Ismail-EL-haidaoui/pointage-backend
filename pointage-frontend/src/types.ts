export interface Admin {
  id: number
  username: string
  role: 'admin' | 'viewer'
}

export interface User {
  id: string
  name: string
  category: 'student' | 'employee'
  status: 'active' | 'suspended'
  face_enrolled: number
  created_at: string
}

export interface AccessLog {
  id: number
  ts: string
  user_id: string | null
  decision: 'authorized' | 'forbidden' | 'unknown'
  score: number | null
  req_id: string | null
}

export interface Alert {
  id: number
  log_id: number
  type: 'forbidden' | 'unknown'
  sent_at: string
  acknowledged: number
  ack_by: number | null
  ack_at: string | null
}

export interface DashboardSummary {
  total_users: number
  enrolled_users: number
  today_passages: number
  pending_alerts: number
}
export interface EnrollSession {
  session: string
  user_id: string
  state: 'pending' | 'capturing' | 'done' | 'failed'
  embeddings_count: number
  started_at: string | null
  ended_at: string | null
}