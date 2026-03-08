import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000',
  timeout: 20000,
})

export const tokenHeaders = token => ({ Authorization: `Bearer ${token}` })
export const errorText = error => {
  const body = error?.response?.data
  if (typeof body === 'string' && body.trim()) return body
  return body?.message || error?.message || 'Something went wrong. Please try again.'
}
export default api
