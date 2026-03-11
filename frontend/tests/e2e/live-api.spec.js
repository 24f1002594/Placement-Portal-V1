import { expect, test } from '@playwright/test'
import { resolve } from 'node:path'

const apiUrl = process.env.VITE_API_URL || 'http://127.0.0.1:5000'
const resumePath = resolve('tests/fixtures/live-resume.docx')
test.use({ timezoneId: 'Asia/Kolkata' })

test('@live registration, approval, hiring, resume, notifications, and export run against Flask', async ({ page, request }) => {
  test.skip(process.env.LIVE_API_E2E !== '1', 'Requires the isolated live API, Redis worker, and MailHog.')
  test.setTimeout(180_000)

  const suffix = `${Date.now()}`
  const studentEmail = `ravi.${suffix}@example.test`
  const companyEmail = `talent.${suffix}@example.test`
  const password = 'Portal-e2e-pass-2026'
  const companyName = `Northstar Labs ${suffix}`
  const jobTitle = 'Cloud Platform Engineer'

  async function login(email, loginPassword = password) {
    await page.goto('/login')
    await page.getByLabel('Email address').fill(email)
    await page.getByLabel('Password').fill(loginPassword)
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await expect(page).not.toHaveURL(/\/login$/)
  }

  async function logout() {
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page).toHaveURL(/\/login$/)
  }

  async function setFutureDate(label, daysFromNow) {
    const value = await page.evaluate(days => {
      const date = new Date()
      date.setDate(date.getDate() + days)
      return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
    }, daysFromNow)
    await page.getByLabel(label).fill(value)
    return value
  }

  await page.goto('/ats')
  await page.getByRole('textbox', { name: 'Resume text' }).fill('Avery Student\nPython developer with Linux, cloud operations, and incident response experience.')
  await page.getByRole('textbox', { name: 'Job description' }).fill('Seeking an engineer with Python, Linux, and cloud operations experience.')
  await page.getByRole('textbox', { name: 'Preferred skills or terms' }).fill('Python, reliability')
  await page.getByRole('button', { name: 'Score resume' }).click()
  await expect(page.getByText('ATS COMPATIBILITY ESTIMATE')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Matched keywords' })).toBeVisible()

  // Register a company through the public form and approve it in the admin UI.
  await page.goto('/register')
  await expect(page.getByRole('button', { name: 'Student', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Company', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Company', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await page.getByLabel('Company name').fill(companyName)
  await page.getByLabel('Company email').fill(companyEmail)
  await page.getByLabel('Password').fill(password)
  await page.getByLabel('Website').fill('https://northstar.example.test')
  await page.getByLabel('HR contact').fill('Hiring Team')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('status')).toContainText('Registration received')

  await login('admin@portal.com', 'admin123')
  await expect(page).toHaveURL(/\/admin$/)
  await page.goto('/admin/companies')
  const companyRow = page.locator('.admin-row').filter({ hasText: companyName })
  await expect(companyRow).toBeVisible()
  await companyRow.getByRole('button', { name: 'Approve', exact: true }).click()
  await expect(companyRow.getByText('Approved', { exact: true })).toBeVisible()
  await logout()

  // The approved company creates a drive, then edits it before admin approval.
  await login(companyEmail)
  await expect(page).toHaveURL(/\/company$/)
  const companyToken = await page.evaluate(() => localStorage.getItem('token'))
  const companyProfileResponse = await request.get(`${apiUrl}/whoami`, { headers: { Authorization: `Bearer ${companyToken}` } })
  const companyId = (await companyProfileResponse.json()).id
  expect((await request.get(`${apiUrl}/analytics/company`, { headers: { Authorization: `Bearer ${companyToken}` } })).ok()).toBeTruthy()
  await page.goto('/company/profile')
  await page.getByRole('button', { name: 'Edit profile' }).click()
  await page.getByLabel('HR contact').fill('Campus Talent Operations')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByRole('status')).toContainText('Company profile updated')
  await page.goto('/company/drives')
  await page.getByRole('link', { name: /Create a drive/ }).click()
  await page.getByLabel('Job title').fill('Platform Engineer Draft')
  await page.getByLabel('CTC (LPA)').fill('22')
  await page.getByLabel('Job description').fill('Build dependable cloud infrastructure for campus products.')
  await page.getByLabel('Skills / preferences').fill('Python, Linux, Redis')
  await page.getByLabel('Minimum CGPA').fill('7')
  await page.getByLabel('Eligible branches (comma separated or All)').fill('CS')
  await page.getByLabel('Graduation years (comma separated or All)').fill('2027')
  const driveDate = await setFutureDate('Placement drive date', 35)
  const applicationDeadline = await setFutureDate('Application deadline', 20)
  const driveResponsePromise = page.waitForResponse(response => response.url().endsWith('/company/new_drive') && response.status() === 200)
  await page.getByRole('button', { name: 'Submit for approval' }).click()
  const driveResponse = await driveResponsePromise
  const createdDrives = await driveResponse.json()
  const driveId = createdDrives[0]?.id
  expect(driveId).toBeTruthy()
  await expect(page.getByText('Platform Engineer Draft')).toBeVisible()
  await page.getByRole('button', { name: 'Edit draft' }).click()
  await expect(page.getByLabel('Job title')).toHaveValue('Platform Engineer Draft')
  await expect(page.getByLabel('Placement drive date')).toHaveValue(driveDate)
  await expect(page.getByLabel('Application deadline')).toHaveValue(applicationDeadline)
  await page.getByLabel('Job title').fill(jobTitle)
  await page.getByRole('button', { name: 'Save and resubmit' }).click()
  await expect(page.getByText(jobTitle)).toBeVisible()

  // Admin approves the edited drive; the student registers and uploads a resume.
  await logout()
  await login('admin@portal.com', 'admin123')
  await page.goto('/admin/drives')
  const driveRow = page.locator('.admin-row').filter({ hasText: companyId }).filter({ hasText: jobTitle })
  await expect(driveRow).toBeVisible()
  await driveRow.getByRole('button', { name: 'Approve', exact: true }).click()
  await expect(driveRow.getByText('Approved', { exact: true })).toBeVisible()
  await logout()

  await page.goto('/register')
  await page.getByLabel('Full name').fill('Ravi Student')
  await page.getByLabel('Email address').fill(studentEmail)
  await page.getByLabel('Password').fill(password)
  await page.getByLabel('Degree / programme').fill('BSc Computer Science')
  await page.getByLabel('Branch').fill('CS')
  await page.getByLabel('Graduation year').fill('2027')
  await page.getByLabel('CGPA (4.0 to 10.0)').fill('8.4')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(/\/login$/)
  await login('admin@portal.com', 'admin123')
  const adminToken = await page.evaluate(() => localStorage.getItem('token'))
  expect((await request.get(`${apiUrl}/analytics/admin`, { headers: { Authorization: `Bearer ${adminToken}` } })).ok()).toBeTruthy()
  await page.goto('/admin')
  await page.getByLabel('Title').fill(`Placement briefing ${suffix}`)
  await page.getByLabel('Message').fill('Interview preparation resources are available in the student portal.')
  await page.getByRole('button', { name: 'Send to students and companies' }).click()
  await expect(page.getByRole('status')).toContainText('Announcement sent to')
  await logout()
  await login(studentEmail)
  await expect(page).toHaveURL(/\/dashboard$/)

  await page.goto('/student/profile')
  await page.getByRole('button', { name: 'Edit profile' }).click()
  await page.getByLabel('Resume summary').fill('Python and Linux projects; interested in infrastructure reliability.')
  await page.getByRole('button', { name: 'Save profile' }).click()
  await expect(page.getByRole('status')).toContainText('Profile updated')
  await page.goto('/student/resume')
  await page.locator('input[type=file]').setInputFiles(resumePath)
  await expect(page.getByText('Replace resume')).toBeVisible()

  // Save, apply, and confirm duplicate prevention through the real API.
  await page.goto('/student/jobs')
  const card = page.locator('.student-drive-card').filter({ hasText: companyName }).filter({ hasText: jobTitle })
  await expect(card.getByRole('heading', { name: jobTitle })).toBeVisible()
  await card.getByRole('button', { name: `Save ${jobTitle}` }).click()
  await expect(card.getByRole('button', { name: `Remove ${jobTitle} from saved items` })).toBeVisible()
  await card.getByRole('button', { name: 'Apply', exact: true }).click()
  await expect(card.getByText('Applied', { exact: true })).toBeVisible()
  const token = await page.evaluate(() => localStorage.getItem('token'))
  const studentAnalytics = await request.get(`${apiUrl}/analytics/student`, { headers: { Authorization: `Bearer ${token}` } })
  expect(studentAnalytics.ok()).toBeTruthy()
  const publicStats = await request.get(`${apiUrl}/api/public/stats`)
  expect(publicStats.ok()).toBeTruthy()
  const duplicate = await request.post(`${apiUrl}/student/drive/apply`, {
    data: { did: driveId },
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(duplicate.status()).toBe(409)

  // Recruiter uses the real bulk shortlist, interview, offer, and resume download flows.
  await logout()
  await login(companyEmail)
  await page.goto(`/company/drives/${encodeURIComponent(driveId)}/applicants`)
  await expect(page.getByRole('heading', { name: `Applicants · ${jobTitle}` })).toBeVisible()
  await page.getByLabel('Select Ravi Student').check()
  await page.getByRole('button', { name: 'Shortlist selected (1)' }).click()
  await expect(page.getByText('Shortlisted', { exact: true })).toBeVisible()
  const interview = await page.evaluate(() => {
    const value = new Date(Date.now() + 7 * 86400_000)
    const local = new Date(value.getTime() - value.getTimezoneOffset() * 60000)
    return local.toISOString().slice(0, 16)
  })
  await page.getByLabel('Interview date and time').fill(interview)
  await page.getByRole('button', { name: 'Schedule', exact: true }).click()
  await expect(page.getByText('Interview scheduled', { exact: true })).toBeVisible()
  const resumeDownload = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Resume', exact: true }).click()
  expect((await resumeDownload).suggestedFilename()).toMatch(/resume/i)
  await page.getByRole('button', { name: 'Send offer', exact: true }).click()
  await expect(page.getByText('Offer received', { exact: true })).toBeVisible()

  // Student accepts the real offer, checks notifications, and downloads a worker-generated CSV.
  await logout()
  await login(studentEmail)
  await page.goto('/student/applications')
  await expect(page.getByText('Offer received', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Accept', exact: true }).click()
  await expect(page.getByText('Offer accepted', { exact: true })).toBeVisible()
  await page.goto('/notifications')
  await expect(page.getByText('Placement offer received', { exact: true })).toBeVisible()
  await page.locator('.notification-row').filter({ hasText: 'Placement offer received' }).getByRole('button', { name: 'Open' }).click()
  await expect(page).toHaveURL(/\/student\/applications$/)
  await page.goto('/notifications')
  await expect(page.getByText(`Placement briefing ${suffix}`, { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Mark all as read' }).click()
  await expect(page.getByText(/0 unread notifications\./)).toBeVisible()

  await page.goto('/student/reports')
  await page.getByRole('button', { name: 'Create CSV export' }).click()
  await expect(page.getByText('completed', { exact: true })).toBeVisible({ timeout: 30_000 })
  const csvDownload = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Download CSV' }).click()
  expect((await csvDownload).suggestedFilename()).toBe('placement-applications.csv')
  const mailhog = await request.get('http://127.0.0.1:8026/api/v2/messages?limit=50')
  expect(mailhog.ok()).toBeTruthy()
  expect(JSON.stringify(await mailhog.json())).toContain('Your placement application export is ready')

  // Exercise the approved-drive closure through the company UI after hiring completes.
  await logout()
  await login(companyEmail)
  await page.goto('/company/drives')
  const liveDriveRow = page.locator('.drive-card').filter({ hasText: jobTitle })
  page.once('dialog', dialog => dialog.accept())
  await liveDriveRow.getByRole('button', { name: 'Close drive' }).click()
  await expect(liveDriveRow.getByText('Closed', { exact: true })).toBeVisible()

  await logout()
  await login('admin@portal.com', 'admin123')
  await page.goto('/analytics/admin')
  await expect(page.getByRole('table', { name: 'Applications and selections by month' })).toBeAttached()
})
