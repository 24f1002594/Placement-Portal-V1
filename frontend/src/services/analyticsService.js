import api, { tokenHeaders } from '../shared/api'

export async function getPublicPlacementStats() {
  const { data } = await api.get('/api/public/stats')
  return data
}

export async function getRoleAnalytics(token, role, params = {}) {
  const endpoint = role === 'student' ? '/analytics/student'
    : role === 'company' ? '/analytics/company' : '/analytics/admin'
  const query = Object.fromEntries(Object.entries(params).filter(([, value]) => Boolean(value)))
  const { data } = await api.get(endpoint, { headers: tokenHeaders(token), params: query })
  return data
}
