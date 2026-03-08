import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyList, StatusPill } from '../../components/ui/PortalUI'
import { dateLabel } from '../../utils/format'
import { evaluateDriveEligibility } from '../../utils/eligibility'

export default function StudentDriveList({ drives, applications, saved = [], user, onApply, onToggleSaved }) {
  const [query, setQuery] = useState('')
  const [eligibility, setEligibility] = useState('all')
  const [sortBy, setSortBy] = useState('deadline')
  const [visibleCount, setVisibleCount] = useState(12)
  const filtered = useMemo(() => drives.filter(drive => {
    const matches = `${drive.company_name} ${drive.title} ${drive.preference || ''}`.toLowerCase().includes(query.toLowerCase())
    const applied = applications.some(application => application.drive_id === drive.id)
    const eligible = evaluateDriveEligibility(user, drive).eligible
    return matches && (eligibility === 'all' || (eligibility === 'eligible' && eligible && !applied) || (eligibility === 'applied' && applied) || (eligibility === 'ineligible' && !eligible && !applied))
  }).sort((a, b) => sortBy === 'ctc-high'
    ? Number(b.ctc || 0) - Number(a.ctc || 0)
    : sortBy === 'ctc-low'
      ? Number(a.ctc || 0) - Number(b.ctc || 0)
      : new Date(a.deadline).getTime() - new Date(b.deadline).getTime()), [drives, applications, query, eligibility, user, sortBy])

  useEffect(() => setVisibleCount(12), [query, eligibility, sortBy])
  const visible = filtered.slice(0, visibleCount)

  return <div className="panel student-discovery">
    <div className="panel-heading drive-heading"><div><div className="auth-kicker">OPPORTUNITIES</div><h2>Placement drives</h2></div><div className="drive-filters"><input aria-label="Search companies or roles" className="form-control" placeholder="Search company or role" value={query} onChange={e => setQuery(e.target.value)} /><select aria-label="Filter drives by eligibility" className="form-select" value={eligibility} onChange={e => setEligibility(e.target.value)}><option value="all">All drives</option><option value="eligible">Eligible</option><option value="ineligible">Not eligible</option><option value="applied">Applied</option></select><select aria-label="Sort drives" className="form-select" value={sortBy} onChange={e => setSortBy(e.target.value)}><option value="deadline">Soonest deadline</option><option value="ctc-high">Highest package</option><option value="ctc-low">Lowest package</option></select></div></div>
    <div className="drive-list student-drive-grid">{visible.map(drive => {
      const applied = applications.some(application => application.drive_id === drive.id)
      const isSaved = saved.some(item => item.id === drive.id)
      const { eligible } = evaluateDriveEligibility(user, drive)
      return <article className="drive-card student-drive-card" key={drive.id}>
        <div className="student-drive-cover"><img className="student-drive-cover-image" src="/covers/opportunity-campus.webp" alt="" width="1600" height="534" loading="lazy" /><span className="student-drive-cover-shade" aria-hidden="true" /><div className="company-avatar">{(drive.company_name || 'C').slice(0, 1).toUpperCase()}</div><span>{drive.company_name}</span><span className="student-drive-spark" aria-hidden="true">✦</span></div>
        <div className="drive-main"><div className="d-flex flex-wrap gap-2 align-items-center"><h3><Link to={`/student/jobs/${encodeURIComponent(drive.id)}`}>{drive.title}</Link></h3><span className="badge rounded-pill text-bg-light">{drive.company_name}</span></div><p>{drive.preference || 'Role details available from the company'}</p><div className="drive-meta"><span>Minimum CGPA {drive.min_cgpa}</span><span>{drive.eligible_branches || 'All branches'}</span><span>Drive date {dateLabel(drive.drive_date)}</span><span>Apply by {dateLabel(drive.deadline)}</span></div></div>
        <div className="drive-action"><button className={`btn btn-sm ${isSaved ? 'btn-primary' : 'btn-outline-secondary'} rounded-pill`} aria-label={isSaved ? `Remove ${drive.title} from saved items` : `Save ${drive.title}`} aria-pressed={isSaved} onClick={() => onToggleSaved(drive.id)}>{isSaved ? 'Saved' : 'Save'}</button>{applied ? <StatusPill status="applied" /> : eligible ? <button className="btn btn-sm btn-primary rounded-pill px-3" onClick={() => onApply(drive.id)}>Apply</button> : <span className="status-badge status-closed" aria-label="You are not eligible for this drive">Not eligible</span>}</div>
      </article>
    })}{filtered.length === 0 && <EmptyList title="No matching drives" detail="Try another company, role, or eligibility filter." action={() => { setQuery(''); setEligibility('all') }} actionLabel="Clear filters" />}</div>
    {filtered.length > visible.length && <div className="text-center mt-3"><button className="btn btn-outline-primary rounded-pill" onClick={() => setVisibleCount(count => count + 12)}>Load more opportunities</button></div>}
  </div>
}
