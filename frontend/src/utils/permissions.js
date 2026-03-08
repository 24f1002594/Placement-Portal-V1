export function getRouteAccess({ loading, token, user }, allowedRoles = []) {
  if (loading) return 'loading'
  if (!token || !user) return 'unauthenticated'
  if (allowedRoles.length && !allowedRoles.includes(user.role)) return 'forbidden'
  return 'allowed'
}
