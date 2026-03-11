import test from 'node:test'
import assert from 'node:assert/strict'
import { evaluateDriveEligibility } from '../src/utils/eligibility.js'
import { getRouteAccess } from '../src/utils/permissions.js'

const student = { branch: 'Computer Science', graduation_year: 2027, cgpa: 8.25 }

test('matches a comma-separated branch, graduation year, and minimum CGPA', () => {
  const drive = { eligible_branches: 'Electrical, Computer Science', eligible_years: '2026,2027', min_cgpa: 8 }
  assert.deepEqual(evaluateDriveEligibility(student, drive), {
    eligible: true, branchMatches: true, yearMatches: true, cgpaMatches: true,
  })
})

test('branch comparison ignores letter case and surrounding whitespace', () => {
  const drive = { eligible_branches: ' computer science , electrical ', eligible_years: '2027', min_cgpa: 7 }
  assert.equal(evaluateDriveEligibility(student, drive).eligible, true)
})

test('All branches and years still enforce the CGPA requirement', () => {
  const drive = { eligible_branches: 'All', eligible_years: 'All', min_cgpa: 8.5 }
  const result = evaluateDriveEligibility(student, drive)
  assert.equal(result.branchMatches, true)
  assert.equal(result.yearMatches, true)
  assert.equal(result.cgpaMatches, false)
  assert.equal(result.eligible, false)
})

test('missing profile values do not accidentally qualify', () => {
  const drive = { eligible_branches: 'CS', eligible_years: '2027', min_cgpa: 6 }
  assert.equal(evaluateDriveEligibility({}, drive).eligible, false)
})

test('route permissions wait for session restoration and reject unauthenticated users', () => {
  assert.equal(getRouteAccess({ loading: true, token: '', user: null }, ['admin']), 'loading')
  assert.equal(getRouteAccess({ loading: false, token: '', user: null }, ['admin']), 'unauthenticated')
})

test('route permissions allow a matching role and reject a different role', () => {
  const session = { loading: false, token: 'jwt', user: { role: 'company' } }
  assert.equal(getRouteAccess(session, ['company']), 'allowed')
  assert.equal(getRouteAccess(session, ['admin']), 'forbidden')
  assert.equal(getRouteAccess(session), 'allowed')
})
