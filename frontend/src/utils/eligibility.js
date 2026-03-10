export function evaluateDriveEligibility(student, drive) {
  const branches = (drive.eligible_branches || 'All').split(',').map(value => value.trim().toLocaleLowerCase())
  const years = (drive.eligible_years || 'All').split(',').map(value => value.trim())
  const branchMatches = branches.includes('all') || branches.includes((student.branch || '').trim().toLocaleLowerCase())
  const yearMatches = years.includes('All') || years.includes(String(student.graduation_year || ''))
  const cgpaMatches = Number(student.cgpa) >= Number(drive.min_cgpa)
  return { eligible: branchMatches && yearMatches && cgpaMatches, branchMatches, yearMatches, cgpaMatches }
}
