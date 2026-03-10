import api from '../shared/api'

export async function scoreResumeText(input) {
  const { data } = await api.post('/api/ats/score', input)
  return data
}

export async function analyzeResumeFile(file, jobDescription, preferences = '') {
  const form = new FormData()
  form.append('resume', file)
  form.append('job_description', jobDescription)
  form.append('preferences', preferences)
  const { data } = await api.post('/api/ats/analyze', form)
  return data
}
