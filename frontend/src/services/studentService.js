import api, { tokenHeaders } from '../shared/api'

export async function getStudentWorkspace(token) {
  const headers = tokenHeaders(token)
  const [driveResponse, applicationResponse, savedResponse] = await Promise.all([
    api.get('/student/drives', { headers }),
    api.get('/student/applications', { headers }),
    api.get('/student/saved', { headers }),
  ])
  return { drives: driveResponse.data || [], applications: applicationResponse.data || [], saved: savedResponse.data || [] }
}

export async function saveStudentDrive(token, driveId) {
  return api.post(`/student/saved/${encodeURIComponent(driveId)}`, {}, { headers: tokenHeaders(token) })
}

export async function removeSavedStudentDrive(token, driveId) {
  return api.delete(`/student/saved/${encodeURIComponent(driveId)}`, { headers: tokenHeaders(token) })
}

export async function withdrawStudentApplication(token, driveId) {
  return api.post(`/student/applications/${encodeURIComponent(driveId)}/withdraw`, {}, { headers: tokenHeaders(token) })
}

export async function respondToStudentOffer(token, driveId, response) {
  return api.post(`/student/applications/${encodeURIComponent(driveId)}/offer`, { response }, { headers: tokenHeaders(token) })
}

export async function getStudentDrive(token, driveId) {
  const { data } = await api.get(`/student/drive/${encodeURIComponent(driveId)}`, { headers: tokenHeaders(token) })
  return data
}

export async function updateStudentProfile(token, values) {
  const { data } = await api.post('/student/update', values, { headers: tokenHeaders(token) })
  return data
}

export async function applyToDrive(token, driveId) {
  const { data } = await api.post('/student/drive/apply', { did: driveId }, { headers: tokenHeaders(token) })
  return data
}

export async function uploadStudentResume(token, file) {
  const form = new FormData()
  form.append('resume', file)
  const { data } = await api.post('/student/resume', form, { headers: tokenHeaders(token) })
  return data
}

export async function requestApplicationExport(token) {
  const { data } = await api.post('/student/report', {}, { headers: tokenHeaders(token) })
  return data
}

export async function getApplicationExportStatus(token, jobId) {
  const { data } = await api.get(`/student/report/status/${encodeURIComponent(jobId)}`, { headers: tokenHeaders(token) })
  return data
}

export async function downloadApplicationExport(token, jobId) {
  const response = await api.get(`/student/report/${encodeURIComponent(jobId)}`, { headers: tokenHeaders(token), responseType: 'blob' })
  return response.data
}
