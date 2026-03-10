import api, { tokenHeaders } from '../shared/api'

export async function getAdminPage(token, resource, params = {}) {
  const { data } = await api.get(`/admin/${resource}`, {
    headers: tokenHeaders(token),
    params: { page: params.page || 1, per_page: params.per_page || 25, ...(params.q ? { q: params.q } : {}) },
  })
  return data
}

export async function getAdminWorkspace(token) {
  const resources = ['companies', 'students', 'drives', 'applications']
  const pages = await Promise.all(resources.map(resource => getAdminPage(token, resource, { per_page: 1 })))
  return Object.fromEntries(resources.map((resource, index) => [resource, pages[index]]))
}

export function runAdminAction(token, path, payload = {}) {
  return api.post(path, payload, { headers: tokenHeaders(token) })
}
