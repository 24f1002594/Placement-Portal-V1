import api, { tokenHeaders } from '../shared/api'

export async function getCompanyDrives(token) {
  const { data } = await api.get('/company/drives', { headers: tokenHeaders(token) })
  return data || []
}

export async function createCompanyDrive(token, values) {
  return api.post('/company/new_drive', values, { headers: tokenHeaders(token) })
}

export function editCompanyDrive(token, driveId, values) {
  return api.patch(`/company/drives/${encodeURIComponent(driveId)}`, values, { headers: tokenHeaders(token) })
}

export function closeCompanyDrive(token, driveId) {
  return api.post(`/company/drives/${encodeURIComponent(driveId)}/close`, {}, { headers: tokenHeaders(token) })
}

export async function updateCompanyProfile(token, values) {
  return api.post('/company/update', values, { headers: tokenHeaders(token) })
}

export async function getDriveApplicants(token, driveId) {
  const { data } = await api.get('/company/drive/applicant', {
    headers: tokenHeaders(token), params: { did: driveId },
  })
  return data || []
}

export async function updateApplicant(token, values) {
  return api.post('/company/drive/applicant/update', values, { headers: tokenHeaders(token) })
}

export async function downloadApplicantResume(token, driveId, studentId) {
  const response = await api.get(`/company/drive/${encodeURIComponent(driveId)}/resume/${encodeURIComponent(studentId)}`, {
    headers: tokenHeaders(token), responseType: 'blob',
  })
  return response.data
}

export async function downloadApplicantsCsv(token, driveId) {
  const response = await api.get(`/company/drives/${encodeURIComponent(driveId)}/applicants/export`, {
    headers: tokenHeaders(token), responseType: 'blob',
  })
  return response.data
}

export async function bulkUpdateApplicants(token, driveId, studentIds, status) {
  const { data } = await api.post(`/company/drives/${encodeURIComponent(driveId)}/applicants/bulk`, { student_ids: studentIds, status }, { headers: tokenHeaders(token) })
  return data
}
