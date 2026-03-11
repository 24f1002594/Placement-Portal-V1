import { expect, test } from '@playwright/test'

const drive = {
  id: 'DRIVE-1', company_name: 'Northstar Labs', title: 'Site Reliability Engineer',
  preference: 'Linux, Python', min_cgpa: 7, eligible_branches: 'CS', eligible_years: '2027',
  drive_date: '2027-01-10T12:00:00Z', deadline: '2027-01-05T18:00:00Z', ctc: 18,
  desc: 'Build resilient systems.', status: 'approved', applicant_count: 1,
}
const responsiveWidths = [360, 768, 1024, 1440, 1920]

async function checkResponsiveWidths(page, screenName, browserName) {
  for (const width of responsiveWidths) {
    await page.setViewportSize({ width, height: 900 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    if (browserName === 'chromium') {
      await page.screenshot({ path: `../output/placement-${screenName}-${width}.png`, fullPage: true })
    }
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

async function installSession(page, role, overrides = {}) {
  await page.addInitScript(() => localStorage.setItem('token', 'browser-e2e-token'))
  await page.route('**/whoami', route => route.fulfill({ json: {
    id: `${role}-1`, email: `${role}@example.test`, role,
    name: role === 'student' ? 'Avery Student' : role === 'company' ? 'Northstar Labs' : 'Placement Admin',
    status: 'approved', cgpa: 8.2, branch: 'CS', graduation_year: 2027,
    student_count: 1, company_count: 1, drive_count: 1, ...overrides,
  } }))
}

test('public screen stays within requested widths and protects role routes', async ({ page, browserName }) => {
  const consoleErrors = []
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()) })
  page.on('pageerror', error => consoleErrors.push(error.message))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Make every placement journey count.' })).toBeVisible()
  for (const width of [360, 768, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: 900 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    if (browserName === 'chromium') await page.screenshot({ path: `../output/placement-landing-${width}.png`, fullPage: true })
  }
  await page.goto('/admin/companies')
  await expect(page).toHaveURL(/\/login$/)
  expect(consoleErrors).toEqual([])
})

test('student saves, applies, withdraws, and responds to an offer', async ({ page, browserName }) => {
  await installSession(page, 'student')
  await page.setViewportSize({ width: 390, height: 844 })
  let saved = []
  let applications = []
  let applicationStatus = 'applied'
  await page.route('**/student/drives', route => route.fulfill({ json: [drive] }))
  await page.route('**/student/applications', route => route.fulfill({ json: applications }))
  await page.route('**/student/saved', route => route.fulfill({ json: saved }))
  await page.route('**/student/saved/DRIVE-1', async route => {
    if (route.request().method() === 'POST') saved = [drive]
    else if (route.request().method() === 'DELETE') saved = []
    await route.fulfill({ status: route.request().method() === 'POST' ? 201 : 200, json: { saved: true } })
  })
  await page.route('**/student/drive/apply', async route => {
    applications = [{ ...drive, drive_id: drive.id, title: drive.title, company: drive.company_name, applied: drive.deadline, status: applicationStatus }]
    await route.fulfill({ json: applications })
  })
  await page.route('**/student/applications/DRIVE-1/withdraw', async route => {
    applicationStatus = 'withdrawn'
    applications = applications.map(item => ({ ...item, status: applicationStatus }))
    await route.fulfill({ json: { message: 'Application withdrawn.' } })
  })
  await page.route(/\/student\/applications\/DRIVE-[12]\/offer$/, async route => {
    applicationStatus = route.request().postDataJSON().response === 'accept' ? 'offer_accepted' : 'offer_declined'
    const driveId = new URL(route.request().url()).pathname.split('/')[3]
    applications = applications.map(item => item.drive_id === driveId ? { ...item, status: applicationStatus } : item)
    await route.fulfill({ json: { message: 'Offer response recorded.', status: applicationStatus } })
  })

  await page.goto('/student/jobs')
  await expect(page.getByRole('navigation', { name: 'Quick navigation' }).getByRole('link', { name: 'Jobs' })).toBeVisible()
  await expect(page.getByRole('heading', { name: drive.title })).toBeVisible()
  await checkResponsiveWidths(page, 'student-jobs', browserName)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: `Save ${drive.title}` }).click()
  await expect(page.getByRole('button', { name: `Remove ${drive.title} from saved items` })).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Apply', exact: true }).click()
  await expect(page.getByText('Your application was submitted.')).toBeVisible()
  await page.getByRole('link', { name: 'Saved', exact: true }).click()
  await expect(page.getByRole('heading', { name: drive.title })).toBeVisible()
  await page.getByRole('link', { name: 'Applications', exact: true }).click()
  await page.getByRole('button', { name: 'Withdraw' }).click()
  await expect(page.getByText('Withdrawn', { exact: true })).toBeVisible()

  applicationStatus = 'offered'
  applications = [...applications, { ...drive, id: 'DRIVE-2', drive_id: 'DRIVE-2', title: 'Platform Engineer', company: drive.company_name, applied: drive.deadline, status: applicationStatus }]
  await page.getByRole('link', { name: 'Jobs', exact: true }).click()
  await page.getByRole('link', { name: 'Applications', exact: true }).click()
  await page.getByRole('button', { name: 'Accept' }).click()
  await expect(page.getByText('Offer accepted', { exact: true })).toBeVisible()
})

test('recruiter can review applicants and send an offer', async ({ page, browserName }) => {
  await installSession(page, 'company')
  let status = 'applied'
  await page.route('**/company/drives', route => route.fulfill({ json: [{ ...drive, status: 'approved' }] }))
  await page.route('**/company/drive/applicant?*', route => route.fulfill({ json: [{
    student_id: 'STUDENT-1', name: 'Avery Student', degree: 'BSc', branch: 'CS',
    graduation_year: 2027, cgpa: 8.2, status, resume_filename: null,
  }] }))
  await page.route('**/company/drive/applicant/update', async route => {
    status = route.request().postDataJSON().status
    await route.fulfill({ json: [] })
  })
  await page.route('**/company/drives/DRIVE-1/applicants/bulk', async route => {
    status = route.request().postDataJSON().status
    await route.fulfill({ json: { updated: 1, applicants: [] } })
  })
  await page.route('**/company/drives/DRIVE-1/applicants/export', route => route.fulfill({ body: 'student_id,name\nSTUDENT-1,Avery Student', contentType: 'text/csv' }))
  await page.goto(`/company/drives/${drive.id}/applicants`)
  await expect(page.getByText('Avery Student')).toBeVisible()
  await checkResponsiveWidths(page, 'company-applicants', browserName)
  const csvDownload = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export CSV' }).click()
  expect((await csvDownload).suggestedFilename()).toMatch(/\.csv$/)
  await page.getByRole('checkbox', { name: 'Select Avery Student' }).check()
  await page.getByRole('button', { name: 'Shortlist selected (1)' }).click()
  await expect(page.getByRole('button', { name: 'Send offer' })).toHaveCount(0)
  await expect(page.getByText('Shortlisted', { exact: true })).toBeVisible()
  await page.getByLabel('Interview date and time').fill('2027-01-02T10:00')
  await page.getByRole('button', { name: 'Schedule' }).click()
  await page.getByRole('button', { name: 'Send offer' }).click()
  await expect(page.getByText('Application updated to offered.')).toBeVisible()
})

test('admin can review directories and approve submitted companies', async ({ page, browserName }) => {
  await installSession(page, 'admin')
  await page.route('**/admin/companies?*', route => route.fulfill({ json: {
    items: [{ id: 'COMPANY-1', name: 'Northstar Labs', email: 'talent@example.test', website: 'https://northstar.example.test', status: 'unapproved' }],
    total: 1, page: 1, per_page: 25, pages: 1,
  } }))
  await page.route('**/admin/students?*', route => route.fulfill({ json: { items: [], total: 0, page: 1, per_page: 25, pages: 0 } }))
  await page.route('**/admin/drives?*', route => route.fulfill({ json: { items: [], total: 0, page: 1, per_page: 25, pages: 0 } }))
  await page.route('**/admin/applications?*', route => route.fulfill({ json: { items: [], total: 0, page: 1, per_page: 25, pages: 0 } }))
  await page.route('**/admin/approve_company/COMPANY-1', route => route.fulfill({ json: [] }))
  await page.route('**/admin/announcements', route => route.fulfill({ status: 201, json: { recipients: 2, message: 'Announcement sent.' } }))
  await page.goto('/admin/companies')
  await expect(page.getByText('Northstar Labs')).toBeVisible()
  await checkResponsiveWidths(page, 'admin-companies', browserName)
  await page.getByRole('button', { name: 'Approve' }).click()
  await page.getByRole('main').getByRole('link', { name: 'Overview', exact: true }).click()
  await page.getByLabel('Title').fill('Placement briefing')
  await page.getByLabel('Message').fill('The briefing begins at 10:00.')
  await page.getByRole('button', { name: 'Send to students and companies' }).click()
  await expect(page.getByText('Announcement sent to 2 users.')).toBeVisible()
})

test('admin mobile navigation shows the active route and empty search can be cleared', async ({ page }) => {
  await installSession(page, 'admin')
  await page.route('**/admin/drives?*', route => route.fulfill({ json: { items: [], total: 0, page: 1, per_page: 25, pages: 0 } }))
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/admin/drives')
  const quickNav = page.getByRole('navigation', { name: 'Quick navigation' })
  await expect(quickNav.getByRole('link', { name: 'Drives' })).toHaveAttribute('aria-current', 'page')
  await page.getByRole('textbox', { name: 'Search drives' }).fill('no-such-drive')
  await expect(page.getByRole('button', { name: 'Clear search' })).toBeVisible()
  await page.getByRole('button', { name: 'Clear search' }).click()
  await expect(page.getByRole('textbox', { name: 'Search drives' })).toHaveValue('')
})

test('student drive search, eligibility filters, sorting, and clear action work together', async ({ page }) => {
  await installSession(page, 'student')
  const eligibleDrive = { ...drive, id: 'DRIVE-1', title: 'Site Reliability Engineer', ctc: 18 }
  const ineligibleDrive = { ...drive, id: 'DRIVE-2', title: 'Platform Engineer', eligible_branches: 'EE', min_cgpa: 9, ctc: 30 }
  await page.route('**/student/drives', route => route.fulfill({ json: [eligibleDrive, ineligibleDrive] }))
  await page.route('**/student/applications', route => route.fulfill({ json: [] }))
  await page.route('**/student/saved', route => route.fulfill({ json: [] }))
  await page.goto('/student/jobs')
  await expect(page.locator('.student-drive-card')).toHaveCount(2)
  await page.getByRole('combobox', { name: 'Filter drives by eligibility' }).selectOption('eligible')
  await expect(page.getByRole('heading', { name: eligibleDrive.title })).toBeVisible()
  await expect(page.locator('.student-drive-card')).toHaveCount(1)
  await page.getByRole('combobox', { name: 'Filter drives by eligibility' }).selectOption('ineligible')
  await expect(page.getByRole('heading', { name: ineligibleDrive.title })).toBeVisible()
  await expect(page.getByLabel('You are not eligible for this drive')).toBeVisible()
  await page.getByRole('textbox', { name: 'Search companies or roles' }).fill('no-matching-role')
  await expect(page.getByText('No matching drives')).toBeVisible()
  await page.getByRole('button', { name: 'Clear filters' }).click()
  await expect(page.getByRole('textbox', { name: 'Search companies or roles' })).toHaveValue('')
  await expect(page.locator('.student-drive-card')).toHaveCount(2)
  await page.getByRole('combobox', { name: 'Sort drives' }).selectOption('ctc-high')
  await expect(page.locator('.student-drive-card').first().getByRole('heading')).toHaveText(ineligibleDrive.title)
})

test('notifications can mark an item read, follow its link, and mark all read', async ({ page }) => {
  await installSession(page, 'student')
  let notifications = [
    { id: 'NOTICE-1', category: 'application', title: 'Application reviewed', message: 'Your application was shortlisted.', link: '/student/applications', created_at: '2026-11-26T10:00:00Z', read_at: null },
    { id: 'NOTICE-2', category: 'portal', title: 'Placement briefing', message: 'The briefing starts at 10.', link: null, created_at: '2026-11-26T09:00:00Z', read_at: null },
  ]
  await page.route('**/notifications/NOTICE-1/read', async route => {
    notifications = notifications.map(item => item.id === 'NOTICE-1' ? { ...item, read_at: '2026-11-27T10:00:00Z' } : item)
    await route.fulfill({ json: { message: 'Notification marked as read.' } })
  })
  await page.route('**/notifications/read-all', async route => {
    notifications = notifications.map(item => ({ ...item, read_at: item.read_at || '2026-11-27T10:00:00Z' }))
    await route.fulfill({ json: { message: 'Notifications marked as read.' } })
  })
  await page.route('**/notifications', route => route.request().isNavigationRequest()
    ? route.fallback()
    : route.fulfill({ json: { items: notifications, unread_count: notifications.filter(item => !item.read_at).length } }))
  await page.route('**/student/applications', route => route.fulfill({ json: [] }))
  await page.goto('/notifications')
  await expect(page.getByText(/2 unread notifications/)).toBeVisible()
  await page.getByRole('button', { name: 'Open' }).click()
  await expect(page).toHaveURL(/\/student\/applications$/)
  await expect.poll(() => notifications[0].read_at).not.toBeNull()
  await page.goto('/notifications')
  await expect(page.getByText(/1 unread notification\./)).toBeVisible()
  await page.getByRole('button', { name: 'Mark all as read' }).click()
  await expect(page.getByText(/0 unread notifications/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Mark all as read' })).toBeDisabled()
})
