import api from './axios'

// --- Auth ---
export const login = (username: string, password: string) => {
  const form = new FormData()
  form.append('username', username)
  form.append('password', password)
  return api.post('/auth/login', form)
}

export const getMe = () => api.get('/auth/me')

// --- Dashboard ---
export const getDashboardSummary = () => api.get('/dashboard/summary')

// --- Users ---
export const getUsers = () => api.get('/users/')
export const getUser = (id: string) => api.get(`/users/${id}`)
export const createUser = (data: object) => api.post('/users/', data)
export const updateUser = (id: string, data: object) => api.patch(`/users/${id}`, data)
export const deleteUser = (id: string) => api.delete(`/users/${id}`)
export const enrollUser = (id: string) => api.post(`/users/${id}/enroll`)
export const getEnrollSession = (userId: string, sessionId: string) =>
  api.get(`/users/${userId}/enroll-session/${sessionId}`)

// --- Logs ---
export const getLogs = (params?: object) => api.get('/logs/', { params })
export const getTodayLogs = () => api.get('/logs/today')
export const getLogStats = () => api.get('/logs/stats')
export const getTodayStats = () => api.get('/logs/stats/today')

// --- Alerts ---
export const getAlerts = (params?: object) => api.get('/alerts/', { params })
export const acknowledgeAlert = (id: number) => api.post(`/alerts/${id}/acknowledge`)
