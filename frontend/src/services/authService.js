import api, { tokenHeaders } from '../shared/api'

export async function signIn(credentials) {
  const { data } = await api.post('/login', credentials)
  return data.access_token
}

export async function fetchCurrentUser(token) {
  const { data } = await api.get('/whoami', { headers: tokenHeaders(token) })
  return data
}

export async function registerAccount(role, values) {
  const path = role === 'student' ? '/student/register' : '/company/register'
  return api.post(path, values)
}

export function requestPasswordReset(email) {
  return api.post('/password-reset/request', { email })
}

export function confirmPasswordReset(token, password) {
  return api.post('/password-reset/confirm', { token, password })
}
