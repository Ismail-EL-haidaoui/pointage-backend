import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getMe } from '../api'
import type { Admin } from '../types'

const nav = [
  { to: '/',           label: '🏠 Dashboard' },
  { to: '/users',      label: '👥 Users' },
  { to: '/logs',       label: '📋 Logs' },
  { to: '/alerts',     label: '🔔 Alerts' },
  { to: '/status',     label: '📡 Live Status' },
]

export default function AppLayout() {
  const navigate = useNavigate()
  const { data } = useQuery<Admin>({
    queryKey: ['me'],
    queryFn: () => getMe().then(r => r.data),
  })

  function logout() {
    localStorage.removeItem('token')
    navigate('/login')
  }

  return (
    <div className="flex h-screen bg-gray-100">
      {/* Sidebar */}
      <aside className="w-56 bg-gray-900 text-white flex flex-col">
        <div className="px-6 py-5 border-b border-gray-700">
          <h1 className="text-lg font-bold tracking-wide">Pointage</h1>
          {data && (
            <p className="text-xs text-gray-400 mt-1">
              {data.username} · <span className="capitalize">{data.role}</span>
            </p>
          )}
        </div>
        <nav className="flex-1 py-4 space-y-1 px-3">
          {nav.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `block px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? 'bg-blue-600 text-white'
                    : 'text-gray-300 hover:bg-gray-700'
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-4 border-t border-gray-700">
          <button
            onClick={logout}
            className="w-full text-left text-sm text-gray-400 hover:text-white transition-colors"
          >
            ⬅ Logout
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto p-6">
        <Outlet />
      </main>
    </div>
  )
}
