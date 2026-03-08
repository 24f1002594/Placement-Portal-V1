import { lazy, Suspense } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'

const StudentDashboard = lazy(() => import('../features/student/StudentDashboard'))

export default function DashboardRoute() {
  const { user, token, refreshUser, setNotice } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.role === 'company') return <Navigate to="/company" replace />
  if (user.role === 'admin') return <Navigate to="/admin" replace />
  const Page = user.role === 'student' ? StudentDashboard : null
  if (!Page) return <Navigate to="/login" replace />
  return <Suspense fallback={<div className="panel analytics-message" role="status">Loading your dashboard…</div>}>
    <Page token={token} user={user} refreshUser={refreshUser} setNotice={setNotice} />
  </Suspense>
}
