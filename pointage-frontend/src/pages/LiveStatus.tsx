import { useState, useEffect } from 'react'
import api from '../api/axios'
import Badge from '../components/Badge'

interface PiStatus {
  status: 'online' | 'offline'
  last_seen?: string
}

export default function LiveStatus() {
  const [status, setStatus] = useState<PiStatus | null>(null)
  const [lastChecked, setLastChecked] = useState<Date>(new Date())

  async function fetchStatus() {
    try {
      await api.get('/dashboard/summary')
      // Backend doesn't have a dedicated status endpoint yet
      // We infer Pi is reachable if the API responds
      setStatus({ status: 'online', last_seen: new Date().toISOString() })
    } catch {
      setStatus({ status: 'offline' })
    }
    setLastChecked(new Date())
  }

  useEffect(() => {
    fetchStatus()
    const id = setInterval(fetchStatus, 10_000)
    return () => clearInterval(id)
  }, [])

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Live Status</h2>

      <div className="bg-white rounded-xl shadow p-6 max-w-md">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-gray-700">Raspberry Pi</h3>
          {status && <Badge value={status.status} />}
        </div>

        <div className="space-y-2 text-sm text-gray-500">
          <div className="flex justify-between">
            <span>Device ID</span>
            <span className="font-mono text-gray-700">pi01</span>
          </div>
          <div className="flex justify-between">
            <span>Broker</span>
            <span className="font-mono text-gray-700">localhost:1883</span>
          </div>
          <div className="flex justify-between">
            <span>Last checked</span>
            <span className="text-gray-700">{lastChecked.toLocaleTimeString()}</span>
          </div>
          {status?.last_seen && (
            <div className="flex justify-between">
              <span>Last seen online</span>
              <span className="text-gray-700">
                {new Date(status.last_seen).toLocaleTimeString()}
              </span>
            </div>
          )}
        </div>

        <button
          onClick={fetchStatus}
          className="mt-5 w-full bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm py-2 rounded-lg transition-colors"
        >
          Refresh now
        </button>
      </div>

      <p className="text-xs text-gray-400 mt-4">Auto-refreshes every 10 seconds.</p>
    </div>
  )
}
