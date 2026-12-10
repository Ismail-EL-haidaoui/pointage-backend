import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getMe } from '../api'
import type { Admin } from '../types'

const nav = [
  { to: '/',       label: 'Dashboard', icon: '▦' },
  { to: '/users',  label: 'Users',     icon: '👥' },
  { to: '/logs',   label: 'Logs',      icon: '📋' },
  { to: '/alerts', label: 'Alerts',    icon: '🔔' },
  { to: '/status', label: 'Live',      icon: '📡' },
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
    <div className="flex h-screen bg-gray-50">
      <aside className="w-60 bg-gray-900 text-white flex flex-col shadow-xl">
        <div className="px-6 py-5 border-b border-gray-700/50">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-blue-400 text-xl">◈</span>
            <h1 className="text-lg font-bold tracking-wide text-white">Pointage</h1>
          </div>
          {data && (
            <p className="text-xs text-gray-400">
              {data.username}<span className="mx-1.5 text-gray-600">·</span>
              <span className="capitalize">{data.role}</span>
            </p>
          )}
        </div>
        <nav className="flex-1 py-4 px-3 space-y-0.5">
          {nav.map(({ to, label, icon }) => (
            <NavLink key={to} to={to} end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-150 ${
                  isActive ? 'bg-blue-600 text-white shadow-sm' : 'text-gray-400 hover:bg-gray-800 hover:text-white'
                }`
              }
            >
              <span className="text-base">{icon}</span>
              <span className="font-medium">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-4 border-t border-gray-700/50">
          <button onClick={logout}
            className="w-full flex items-center gap-2 text-sm text-gray-400 hover:text-white transition-colors px-3 py-2 rounded-lg hover:bg-gray-800"
          >
            <span>↩</span><span>Logout</span>
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-auto">
        <div className="p-6 max-w-7xl mx-auto animate-fade-in">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
