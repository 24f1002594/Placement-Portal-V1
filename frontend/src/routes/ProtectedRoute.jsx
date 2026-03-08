import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'
import { getRouteAccess } from '../utils/permissions'

export default function ProtectedRoute({ allowedRoles, children }) {
  const { user, token, loading } = useAuth()
  const location = useLocation()
  const access = getRouteAccess({ loading, token, user }, allowedRoles)
  if (access === 'loading') return <div className="panel analytics-message" role="status">Restoring your session…</div>
  if (access === 'unauthenticated') return <Navigate to="/login" state={{ from: location }} replace />
  if (access === 'forbidden') return <Navigate to="/dashboard" replace />
  return children || <Outlet />
}
