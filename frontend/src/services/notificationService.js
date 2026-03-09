import api, { tokenHeaders } from '../shared/api'

export async function getNotifications(token) {
  const { data } = await api.get('/notifications', { headers: tokenHeaders(token) })
  return data
}

export function markNotificationRead(token, notificationId) {
  return api.post(`/notifications/${encodeURIComponent(notificationId)}/read`, {}, { headers: tokenHeaders(token) })
}

export function markAllNotificationsRead(token) {
  return api.post('/notifications/read-all', {}, { headers: tokenHeaders(token) })
}
