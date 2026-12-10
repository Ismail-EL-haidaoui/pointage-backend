import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getUsers, createUser, updateUser, deleteUser, enrollUser, getEnrollSession } from '../api'
import Badge from '../components/Badge'
import type { User, EnrollSession } from '../types'

const empty = { name: '', category: 'student', status: 'active' }
const PI_HOSTNAME = import.meta.env.VITE_PI_HOSTNAME ?? 'pointage.local'
const STREAM_PORT = import.meta.env.VITE_STREAM_PORT ?? '8080'
const STREAM_URL  = `http://${PI_HOSTNAME}:${STREAM_PORT}/stream`

export default function Users() {
  const qc = useQueryClient()
  const [search, setSearch]   = useState('')
  const [modal, setModal]     = useState<'create' | 'edit' | null>(null)
  const [form, setForm]       = useState<any>(empty)

  // Enroll stream state
  const [enrolling, setEnrolling]       = useState<{ userId: string; sessionId: string; userName: string } | null>(null)
  const [sessionState, setSessionState] = useState<EnrollSession | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const { data: users = [], isLoading } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: () => getUsers().then(r => r.data),
  })

  const createMut = useMutation({
    mutationFn: (d: any) => createUser(d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); setModal(null) },
  })

  const updateMut = useMutation({
    mutationFn: ({ id, d }: any) => updateUser(id, d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); setModal(null) },
  })

  const deleteMut = useMutation({
    mutationFn: (id: string) => deleteUser(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })

  const enrollMut = useMutation({
    mutationFn: (id: string) => enrollUser(id),
    onSuccess: (res, userId) => {
      const sessionId = res.data.session
      const user = users.find(u => u.id === userId)
      setEnrolling({ userId, sessionId, userName: user?.name ?? userId })
      setSessionState(null)
    },
  })

  // Keep a ref to enrolling so the interval callback always has current values
  const enrollingRef = useRef<{ userId: string; sessionId: string; userName: string } | null>(null)
  useEffect(() => { enrollingRef.current = enrolling }, [enrolling])

  // Poll session state while enrolling
  useEffect(() => {
    if (!enrolling) return

    pollRef.current = setInterval(async () => {
      const current = enrollingRef.current
      if (!current) return
      try {
        const res = await getEnrollSession(current.userId, current.sessionId)
        const s: EnrollSession = res.data
        setSessionState(s)
        if (s.state === 'done' || s.state === 'failed') {
          clearInterval(pollRef.current!)
          qc.invalidateQueries({ queryKey: ['users'] })
        }
      } catch {
        // session may not exist yet on first poll
      }
    }, 1500)

    return () => clearInterval(pollRef.current!)
  }, [enrolling])

  function closeEnrollModal() {
    clearInterval(pollRef.current!)
    setEnrolling(null)
    setSessionState(null)
  }

  const filtered = users.filter(u =>
    u.name.toLowerCase().includes(search.toLowerCase()) ||
    u.id.toLowerCase().includes(search.toLowerCase())
  )

  function openEdit(u: User) {
    setForm({ id: u.id, name: u.name, category: u.category, status: u.status })
    setModal('edit')
  }

  function handleDelete(u: User) {
    if (confirm(`Delete user "${u.name}"?`)) deleteMut.mutate(u.id)
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (modal === 'create') createMut.mutate(form)
    else updateMut.mutate({ id: form.id, d: { name: form.name, category: form.category, status: form.status } })
  }

  const stateColor = {
    pending:   'text-gray-500',
    capturing: 'text-blue-600',
    done:      'text-green-600',
    failed:    'text-red-600',
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold text-gray-800">Users</h2>
        <button
          onClick={() => { setForm(empty); setModal('create') }}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-blue-700"
        >
          + New User
        </button>
      </div>

      <div className="mb-4">
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search by name or ID..."
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm w-72 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase">
            <tr>
              {['ID', 'Name', 'Category', 'Status', 'Enrolled', 'Actions'].map(h => (
                <th key={h} className="px-4 py-3 text-left">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-400">Loading...</td></tr>
            ) : filtered.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-400">No users found</td></tr>
            ) : filtered.map(u => (
              <tr key={u.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 font-mono text-xs text-gray-500">{u.id.slice(0, 8)}…</td>
                <td className="px-4 py-3 font-medium text-gray-800">{u.name}</td>
                <td className="px-4 py-3"><Badge value={u.category} /></td>
                <td className="px-4 py-3"><Badge value={u.status} /></td>
                <td className="px-4 py-3">{u.face_enrolled ? '✅ Yes' : '❌ No'}</td>
                <td className="px-4 py-3">
                  <div className="flex gap-2">
                    <button onClick={() => openEdit(u)} className="text-blue-600 hover:underline text-xs">Edit</button>
                    <button
                      onClick={() => enrollMut.mutate(u.id)}
                      disabled={enrollMut.isPending}
                      className="text-green-600 hover:underline text-xs disabled:opacity-40"
                    >
                      Enroll
                    </button>
                    <button onClick={() => handleDelete(u)} className="text-red-500 hover:underline text-xs">Delete</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Enrollment live stream modal */}
      {enrolling && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl shadow-2xl p-6 w-full max-w-lg">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-gray-800">
                Enrolling — {enrolling.userName}
              </h3>
              {(sessionState?.state === 'done' || sessionState?.state === 'failed') && (
                <button onClick={closeEnrollModal} className="text-gray-400 hover:text-gray-600 text-xl">✕</button>
              )}
            </div>

            {/* Live stream */}
            <div className="rounded-xl overflow-hidden bg-black mb-4 aspect-video flex items-center justify-center">
              <img
                src={STREAM_URL}
                alt="Live enrollment feed"
                className="w-full h-full object-contain"
                onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
              />
            </div>

            {/* Status */}
            <div className="text-center">
              {!sessionState && (
                <p className="text-gray-500 text-sm">Starting enrollment…</p>
              )}
              {sessionState && (
                <>
                  <p className={`font-semibold text-sm capitalize ${stateColor[sessionState.state]}`}>
                    {sessionState.state === 'capturing' && `Capturing… ${sessionState.embeddings_count} frames captured`}
                    {sessionState.state === 'done' && '✅ Enrollment complete!'}
                    {sessionState.state === 'failed' && '❌ Enrollment failed — try again'}
                    {sessionState.state === 'pending' && 'Waiting for Pi…'}
                  </p>
                  {sessionState.state === 'capturing' && (
                    <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-500 h-2 rounded-full transition-all"
                        style={{ width: `${Math.min(100, (sessionState.embeddings_count / 15) * 100)}%` }}
                      />
                    </div>
                  )}
                </>
              )}
            </div>

            {(sessionState?.state === 'done' || sessionState?.state === 'failed') && (
              <div className="mt-4 flex justify-center">
                <button
                  onClick={closeEnrollModal}
                  className="px-6 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700"
                >
                  Close
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Create / Edit modal */}
      {modal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-bold mb-4">{modal === 'create' ? 'New User' : 'Edit User'}</h3>
            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                <input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
                  className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                <select value={form.category} onChange={e => setForm({ ...form, category: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="student">Student</option>
                  <option value="employee">Employee</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                <select value={form.status} onChange={e => setForm({ ...form, status: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="active">Active</option>
                  <option value="suspended">Suspended</option>
                </select>
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setModal(null)}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">Cancel</button>
                <button type="submit"
                  className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700">
                  {modal === 'create' ? 'Create' : 'Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}