import { useState } from 'react'
import { login as apiLogin } from '../api'

export function useAuth() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const token = localStorage.getItem('token')
  const isAuthenticated = !!token

  async function loginFn(username: string, password: string) {
    setLoading(true)
    setError(null)
    try {
      const res = await apiLogin(username, password)
      localStorage.setItem('token', res.data.access_token)
      return true
    } catch {
      setError('Invalid username or password')
      return false
    } finally {
      setLoading(false)
    }
  }

  function logout() {
    localStorage.removeItem('token')
    window.location.href = '/login'
  }

  return { isAuthenticated, loginFn, logout, loading, error }
}
