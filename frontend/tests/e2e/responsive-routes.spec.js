import { expect, test } from '@playwright/test'
import { mkdirSync, writeFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'

test.describe.configure({ timeout: 120_000 })

const widths = [360, 768, 1024, 1280, 1440, 1920]
const outputDirectory = '../output/responsive'
const apiOrigin = new URL(process.env.VITE_API_URL || 'http://127.0.0.1:5000').origin
mkdirSync(outputDirectory, { recursive: true })

const student = {
  id: 'STUDENT-1', email: 'student@example.test', role: 'student', name: 'Avery Student',
  degree: 'BSc', status: false, cgpa: 8.2, branch: 'CS', graduation_year: 2027,
  resume: 'Python and systems projects', resume_filename: '',
}
const company = {
  id: 'COMPANY-1', email: 'company@example.test', role: 'company', name: 'Northstar Labs',
  website: 'https://northstar.example.test', poc: 'Talent Team', status: 'approved',
}
const admin = {
  id: 'ADMIN-1', email: 'admin@example.test', role: 'admin', name: 'Placement Admin', status: 'approved',
  student_count: 1, company_count: 1, drive_count: 1,
}
const studentDrive = {
  id: 'DRIVE-1', company_name: 'Northstar Labs', company_website: 'https://northstar.example.test',
  title: 'Site Reliability Engineer', desc: 'Build reliable systems.', preference: 'Linux, Python',
  min_cgpa: 7, eligible_branches: 'CS', eligible_years: '2027',
  drive_date: '2027-01-10T12:00:00Z', deadline: '2027-01-05T18:00:00Z', ctc: 18,
}
const companyDrive = {
  ...studentDrive, company_id: 'COMPANY-1', status: 'unapproved', applicant_count: 0,
}
const pageData = { items: [], total: 0, page: 1, per_page: 25, pages: 0 }
const publicAnalytics = {
  total_students: 0, total_companies: 0, total_drives: 0, total_placements: 0, avg_ctc: 0,
  monthly_trend: [], status_distribution: {}, top_companies: [], top_skills: [],
}
const roleAnalytics = {
  total_applications: 0, under_review: 0, shortlisted: 0, interview_invitations: 0, selected: 0,
  active_job_openings: 0, total_applicants: 0, shortlisted_candidates: 0, interview_conversion_rate: 0,
  total_students: 0, eligible_students: 0, placed_students: 0, placement_percentage: 0,
  eligible_placed_students: 0, eligible_placement_percentage: 0,
  monthly_trend: [], status_distribution: {}, department_placements: [], company_hiring: [],
  yearly_placements: [], salary: { average_ctc: 0, highest_ctc: 0, median_ctc: 0 },
}

async function installAuthenticatedRouteMocks(page, account) {
  await page.addInitScript(() => localStorage.setItem('token', 'responsive-e2e-token'))
  await page.route(`${apiOrigin}/**`, route => {
    const { pathname } = new URL(route.request().url())
    if (pathname === '/whoami') return route.fulfill({ json: account })
    if (pathname === '/student/drives') return route.fulfill({ json: [studentDrive] })
    if (pathname === '/student/applications') return route.fulfill({ json: [] })
    if (pathname === '/student/saved') return route.fulfill({ json: [studentDrive] })
    if (pathname === '/student/drive/DRIVE-1') return route.fulfill({ json: studentDrive })
    if (pathname === '/company/drives') return route.fulfill({ json: [companyDrive] })
    if (pathname === '/company/drive/applicant') return route.fulfill({ json: [] })
    if (pathname.startsWith('/admin/')) return route.fulfill({ json: pageData })
    if (pathname === '/notifications') return route.fulfill({ json: { items: [], unread_count: 0 } })
    if (pathname === '/api/public/stats') return route.fulfill({ json: publicAnalytics })
    if (pathname.startsWith('/analytics/')) return route.fulfill({ json: roleAnalytics })
    return route.fulfill({ json: [] })
  })
}

function collectAccessibilityIssues(audit, route, width, theme, issues) {
  for (const violation of audit.violations) for (const node of violation.nodes) {
    const contrast = node.any?.find(check => check.id === 'color-contrast')?.data || {}
    const key = JSON.stringify({ theme, rule: violation.id, target: node.target, fg: contrast.fgColor, bg: contrast.bgColor, ratio: contrast.contrastRatio })
    const item = issues.get(key) || { theme, rule: violation.id, target: node.target, html: node.html, fg: contrast.fgColor, bg: contrast.bgColor, ratio: contrast.contrastRatio, routes: [], widths: [] }
    if (!item.routes.includes(route)) item.routes.push(route)
    if (!item.widths.includes(width)) item.widths.push(width)
    issues.set(key, item)
  }
}

async function inspectKeyboardOrder(page) {
  const stopCount = await page.evaluate(() => [...document.querySelectorAll('a[href],button:not(:disabled),input:not(:disabled):not([type="hidden"]),select:not(:disabled),textarea:not(:disabled),[tabindex]:not([tabindex="-1"])')]
    .filter(element => {
      const style = getComputedStyle(element)
      const rect = element.getBoundingClientRect()
      return style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 0 && rect.height > 0 && !element.closest('[aria-hidden="true"]')
    }).length)
  for (let index = 0; index < stopCount; index += 1) {
    await page.keyboard.press('Tab')
    const focus = await page.evaluate(() => {
      const candidates = [...document.querySelectorAll('a[href],button:not(:disabled),input:not(:disabled):not([type="hidden"]),select:not(:disabled),textarea:not(:disabled),[tabindex]:not([tabindex="-1"])')]
      const element = document.activeElement
      const style = getComputedStyle(element)
      const rect = element.getBoundingClientRect()
      return { index: candidates.indexOf(element), tag: element.tagName, label: element.getAttribute('aria-label') || element.innerText || element.getAttribute('name') || '', visible: rect.width > 0 && rect.height > 0, focusVisible: element.matches(':focus-visible'), outline: parseFloat(style.outlineWidth) || 0, shadow: style.boxShadow }
    })
    expect(focus.index, 'Keyboard focus should advance to a real control').toBeGreaterThanOrEqual(0)
    expect(focus.visible, 'Keyboard focus should stay visible').toBeTruthy()
    expect(focus.outline > 0 || focus.shadow !== 'none', `Keyboard focus needs a visible indicator at ${page.url()} (${focus.tag}: ${focus.label})`).toBeTruthy()
  }
}

async function inspectRouteAtWidths(page, route, browserName, role, accessibilityIssues) {
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (message.type() === 'error') errors.push(`console: ${message.text()}`)
  })
  await page.goto(route)
  await expect(page.locator('main')).toBeVisible()
  await expect(page.locator('main')).not.toContainText('Loading', { timeout: 30_000 })
  await expect(page.locator('main')).not.toBeEmpty()

  const fullTabRoutes = ['/register', '/student', '/student/jobs', '/company/drives/new', '/company/drives/DRIVE-1/applicants', '/admin', '/admin/applications', '/notifications', '/analytics/admin']
  if (fullTabRoutes.includes(route)) await inspectKeyboardOrder(page)
  else {
    await page.keyboard.press('Tab')
    const focus = await page.evaluate(() => {
      const element = document.activeElement
      const style = getComputedStyle(element)
      const rect = element.getBoundingClientRect()
      return { tag: element.tagName, visible: rect.width > 0 && rect.height > 0, outline: parseFloat(style.outlineWidth) || 0, shadow: style.boxShadow }
    })
    expect(focus.tag).not.toBe('BODY')
    expect(focus.visible).toBeTruthy()
    expect(focus.outline > 0 || focus.shadow !== 'none').toBeTruthy()
  }

  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 })
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    if (route === '/student/jobs' && width === 360) {
      const alignment = await page.evaluate(() => {
        const heading = document.querySelector('.student-discovery .drive-heading > div:first-child')
        const filters = document.querySelector('.student-discovery .drive-filters')
        return { headingLeft: heading?.getBoundingClientRect().left, filtersLeft: filters?.getBoundingClientRect().left }
      })
      expect(alignment.headingLeft).toBeCloseTo(alignment.filtersLeft, 0)
    }
    if (route === '/student/profile' && width === 360) {
      const upload = await page.locator('.resume-upload input[type="file"]').evaluate(element => ({
        width: element.getBoundingClientRect().width,
        parentWidth: element.parentElement.getBoundingClientRect().width,
        overflowing: element.scrollWidth > element.clientWidth,
      }))
      expect(upload.width).toBeGreaterThan(120)
      expect(upload.overflowing).toBeFalsy()
      expect(upload.width).toBeLessThan(upload.parentWidth)
    }
    if (width === 360 || width === 1440) {
      const audit = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
        .analyze()
      collectAccessibilityIssues(audit, route, width, 'light', accessibilityIssues)
    }
    if (width === 360) {
      await page.getByRole('button', { name: 'Switch to dark theme' }).click()
      await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
      await page.waitForTimeout(300)
      await expect(page.getByRole('button', { name: 'Switch to light theme' })).toBeVisible()
      await expect.poll(() => page.evaluate(() => localStorage.getItem('placement-portal-theme'))).toBe('dark')
      const darkAudit = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
        .analyze()
      collectAccessibilityIssues(darkAudit, route, width, 'dark', accessibilityIssues)
      await page.getByRole('button', { name: 'Switch to light theme' }).click()
      await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
      await page.waitForTimeout(300)
      await expect(page.getByRole('button', { name: 'Switch to dark theme' })).toBeVisible()
      await expect.poll(() => page.evaluate(() => localStorage.getItem('placement-portal-theme'))).toBe('light')
    }
    if (browserName === 'chromium') {
      const slug = route.split('/').filter(Boolean).join('-').replace(/[^a-z0-9-]/gi, '-') || 'home'
      await page.screenshot({ path: `${outputDirectory}/${role}-${slug}-${width}.png`, fullPage: true })
    }
  }
  expect(errors).toEqual([])
}

test('public routes stay within all requested widths and expose visible keyboard focus', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Responsive screenshots are recorded in Chromium; all three engines run core workflow coverage.')
  await page.route(`${apiOrigin}/**`, route => {
    const { pathname } = new URL(route.request().url())
    if (pathname === '/api/public/stats') return route.fulfill({ json: publicAnalytics })
    return route.fulfill({ json: [] })
  })
  const accessibilityIssues = new Map()
  for (const route of ['/login', '/register', '/forgot-password', '/reset-password?token=responsive-test', '/ats', '/analytics']) {
    await inspectRouteAtWidths(page, route, browserName, 'public', accessibilityIssues)
  }
  writeFileSync(`${outputDirectory}/axe-public.json`, JSON.stringify([...accessibilityIssues.values()], null, 2))
  expect([...accessibilityIssues.values()], 'Automated WCAG A/AA violations on public routes').toEqual([])
})

test('student routes stay within all requested widths and expose visible keyboard focus', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Responsive screenshots are recorded in Chromium; all three engines run core workflow coverage.')
  await installAuthenticatedRouteMocks(page, student)
  const accessibilityIssues = new Map()
  for (const route of ['/student', '/student/jobs', '/student/jobs/DRIVE-1', '/student/applications', '/student/saved', '/student/profile', '/student/resume', '/student/reports', '/analytics/student', '/notifications', '/settings']) {
    await inspectRouteAtWidths(page, route, browserName, 'student', accessibilityIssues)
  }
  writeFileSync(`${outputDirectory}/axe-student.json`, JSON.stringify([...accessibilityIssues.values()], null, 2))
  expect([...accessibilityIssues.values()], 'Automated WCAG A/AA violations on student routes').toEqual([])
})

test('company routes stay within all requested widths and expose visible keyboard focus', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Responsive screenshots are recorded in Chromium; all three engines run core workflow coverage.')
  await installAuthenticatedRouteMocks(page, company)
  const accessibilityIssues = new Map()
  for (const route of ['/company', '/company/profile', '/company/drives', '/company/drives/new', '/company/drives/DRIVE-1/edit', '/company/drives/DRIVE-1/applicants', '/analytics/company', '/notifications', '/settings']) {
    await inspectRouteAtWidths(page, route, browserName, 'company', accessibilityIssues)
  }
  writeFileSync(`${outputDirectory}/axe-company.json`, JSON.stringify([...accessibilityIssues.values()], null, 2))
  expect([...accessibilityIssues.values()], 'Automated WCAG A/AA violations on company routes').toEqual([])
})

test('admin routes stay within all requested widths and expose visible keyboard focus', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Responsive screenshots are recorded in Chromium; all three engines run core workflow coverage.')
  await installAuthenticatedRouteMocks(page, admin)
  const accessibilityIssues = new Map()
  for (const route of ['/admin', '/admin/companies', '/admin/students', '/admin/drives', '/admin/applications', '/analytics/admin', '/notifications', '/settings']) {
    await inspectRouteAtWidths(page, route, browserName, 'admin', accessibilityIssues)
  }
  writeFileSync(`${outputDirectory}/axe-admin.json`, JSON.stringify([...accessibilityIssues.values()], null, 2))
  expect([...accessibilityIssues.values()], 'Automated WCAG A/AA violations on admin routes').toEqual([])
})

test('synthetic theme interaction presents within 200ms in Chromium', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'Event Timing API is measured in Chromium.')
  await page.addInitScript(() => {
    window.__eventTimings = []
    if ('PerformanceObserver' in window && PerformanceObserver.supportedEntryTypes?.includes('event')) {
      new PerformanceObserver(list => {
        for (const entry of list.getEntries()) {
          if (entry.interactionId) window.__eventTimings.push({ name: entry.name, duration: entry.duration, interactionId: entry.interactionId })
        }
      }).observe({ type: 'event', buffered: true, durationThreshold: 16 })
    }
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Switch to dark theme' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
  const { timings, eventTimingSupported } = await page.evaluate(() => ({
    timings: window.__eventTimings || [],
    eventTimingSupported: PerformanceObserver.supportedEntryTypes?.includes('event') || false,
  }))
  test.skip(!eventTimingSupported, 'This Chromium build does not expose Event Timing entries.')
  if (!timings.length) {
    writeFileSync(`${outputDirectory}/synthetic-interaction.json`, JSON.stringify({ kind: 'single synthetic Event Timing interaction (not field INP)', measured: false, note: 'No interaction entry crossed the browser reporting threshold in this run.' }, null, 2))
    return
  }
  const worst = Math.max(...timings.map(entry => entry.duration))
  writeFileSync(`${outputDirectory}/synthetic-interaction.json`, JSON.stringify({ kind: 'single synthetic Event Timing interaction (not field INP)', entries: timings, worstDurationMs: worst }, null, 2))
  expect(worst, 'Synthetic interaction presentation delay target').toBeLessThan(200)
})
