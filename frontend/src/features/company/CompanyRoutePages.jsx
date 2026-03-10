import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { EmptyList, ErrorState, LoadingState, SectionTitle } from '../../components/ui/PortalUI'
import { useAuth } from '../auth/AuthContext'
import { errorText } from '../../shared/api'
import useCompanyWorkspace from './useCompanyWorkspace'
import { ApplicantRow, CompanyApprovalNotice, CompanyDriveForm, CompanyDriveList } from './CompanyShared'

export function CompanyOverviewPage() {
  const auth = useAuth()
  const workspace = useCompanyWorkspace(auth)
  const navigate = useNavigate()
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  if (workspace.loading) return <LoadingState label="Loading company overview" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.loadDrives().catch(() => {})} />
  return <section>
    <SectionTitle eyebrow="RECRUITER WORKSPACE" title={`Welcome, ${auth.user.name}.`} detail="Review your hiring activity and continue managing placement drives." />
    <div className="row g-3 mb-4"><div className="col-sm-6 col-xl-3"><div className="stat-card"><div><small>Placement drives</small><strong>{workspace.drives.length}</strong></div></div></div><div className="col-sm-6 col-xl-3"><div className="stat-card stat-green"><div><small>Applicants</small><strong>{workspace.drives.reduce((sum, drive) => sum + Number(drive.applicant_count || 0), 0)}</strong></div></div></div><div className="col-sm-6 col-xl-3"><div className="stat-card stat-violet"><div><small>Approved drives</small><strong>{workspace.drives.filter(drive => drive.status === 'approved').length}</strong></div></div></div></div>
    <div className="d-flex flex-wrap gap-2 mb-4"><Link className="btn btn-primary rounded-pill" to="/company/drives/new">＋ Create a drive</Link><Link className="btn btn-outline-secondary rounded-pill" to="/company/drives">View drives</Link><Link className="btn btn-outline-secondary rounded-pill" to="/company/profile">Company profile</Link><Link className="btn btn-outline-secondary rounded-pill" to="/analytics/company">Recruitment analytics</Link></div>
    <CompanyDriveList drives={workspace.drives.slice(0, 5)} onViewApplicants={drive => navigate(`/company/drives/${encodeURIComponent(drive.id)}/applicants`)} onEdit={drive => navigate(`/company/drives/${encodeURIComponent(drive.id)}/edit`)} onClose={driveId => workspace.closeDrive(driveId)} />
  </section>
}

export function CompanyProfilePage() {
  const auth = useAuth()
  const workspace = useCompanyWorkspace(auth)
  const [profile, setProfile] = useState(auth.user)
  const [editing, setEditing] = useState(false)
  useEffect(() => setProfile(auth.user), [auth.user])
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  async function submit(event) {
    event.preventDefault()
    if (await workspace.updateProfile(profile)) setEditing(false)
  }
  return <section><SectionTitle eyebrow="COMPANY MANAGEMENT" title="Company profile" detail="Maintain the company information used by the placement office and students." action={<Link className="btn btn-outline-secondary rounded-pill" to="/company">Overview</Link>} />
    <div className="panel company-profile"><div className="panel-heading"><div><div className="auth-kicker">ORGANIZATION DETAILS</div><h2>{auth.user.name}</h2></div><button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => setEditing(value => !value)}>{editing ? 'Cancel' : 'Edit profile'}</button></div>
      {editing ? <form className="d-grid gap-3" onSubmit={submit}><label className="form-label">Company name<input className="form-control mt-1" value={profile.name || ''} onChange={event => setProfile({ ...profile, name: event.target.value })} required /></label><label className="form-label">Website<input type="url" className="form-control mt-1" value={profile.website || ''} onChange={event => setProfile({ ...profile, website: event.target.value })} required /></label><label className="form-label">HR contact<input className="form-control mt-1" value={profile.poc || ''} onChange={event => setProfile({ ...profile, poc: event.target.value })} required /></label><button className="btn btn-primary rounded-pill" disabled={workspace.loading}>Save changes</button></form> : <dl className="profile-data"><div><dt>Company ID</dt><dd>{auth.user.id}</dd></div><div><dt>Website</dt><dd><a href={auth.user.website} target="_blank" rel="noreferrer">{auth.user.website}</a></dd></div><div><dt>HR contact</dt><dd>{auth.user.poc}</dd></div><div><dt>Email</dt><dd>{auth.user.email}</dd></div></dl>}
    </div>
  </section>
}

export function CompanyDrivesPage() {
  const auth = useAuth()
  const workspace = useCompanyWorkspace(auth)
  const navigate = useNavigate()
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  if (workspace.loading) return <LoadingState label="Loading placement drives" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.loadDrives().catch(() => {})} />
  return <section><SectionTitle eyebrow="JOB LISTINGS" title="Your placement drives" detail="Create drives for institute approval and open applicant lists for approved drives." action={<Link className="btn btn-primary rounded-pill" to="/company/drives/new">＋ Create a drive</Link>} /><CompanyDriveList drives={workspace.drives} onViewApplicants={drive => navigate(`/company/drives/${encodeURIComponent(drive.id)}/applicants`)} onEdit={drive => navigate(`/company/drives/${encodeURIComponent(drive.id)}/edit`)} onClose={driveId => workspace.closeDrive(driveId)} /></section>
}

export function CompanyCreateDrivePage() {
  const auth = useAuth()
  const workspace = useCompanyWorkspace(auth)
  const navigate = useNavigate()
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  return <section><SectionTitle eyebrow="JOB LISTINGS" title="Create placement drive" detail="New drives are sent to the placement office for approval." action={<Link className="btn btn-outline-secondary rounded-pill" to="/company/drives">Back to drives</Link>} /><CompanyDriveForm onSubmit={async values => { const done = await workspace.createDrive(values); if (done) navigate('/company/drives'); return done }} /></section>
}

export function CompanyEditDrivePage() {
  const auth = useAuth()
  const { driveId } = useParams()
  const workspace = useCompanyWorkspace(auth)
  const navigate = useNavigate()
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  if (workspace.loading) return <LoadingState label="Loading drive details" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.loadDrives().catch(() => {})} />
  const drive = workspace.drives.find(item => String(item.id) === String(driveId))
  if (!drive || drive.status !== 'unapproved') return <div className="panel"><h1 className="h4">Drive cannot be edited</h1><p className="text-secondary">Only your drives awaiting review can be changed.</p><Link to="/company/drives">Back to your drives</Link></div>
  const dateValue = value => {
    if (!value) return ''
    const raw = String(value)
    const datePart = raw.match(/^\d{4}-\d{2}-\d{2}/)?.[0]
    if (datePart) return datePart
    const parsed = new Date(raw)
    return Number.isNaN(parsed.valueOf()) ? '' : parsed.toISOString().slice(0, 10)
  }
  const initialValues = { title: drive.title, desc: drive.desc, pref: drive.preference || '', min_cgpa: drive.min_cgpa, ctc: drive.ctc, eligible_branches: drive.eligible_branches || 'All', eligible_years: drive.eligible_years || 'All', drive_date: dateValue(drive.drive_date), deadline: dateValue(drive.deadline) }
  return <section><SectionTitle eyebrow="JOB LISTINGS" title="Edit drive draft" detail="Changes to a drive awaiting review will be resubmitted to the placement office." action={<Link className="btn btn-outline-secondary rounded-pill" to="/company/drives">Cancel</Link>} /><CompanyDriveForm initialValues={initialValues} submitLabel="Save and resubmit" onSubmit={async values => { const saved = await workspace.editDrive(drive.id, values); if (saved) navigate('/company/drives'); return saved }} /></section>
}

export function CompanyApplicantsPage() {
  const auth = useAuth()
  const { driveId } = useParams()
  const workspace = useCompanyWorkspace(auth)
  const [applicants, setApplicants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState([])
  const drive = workspace.drives.find(item => String(item.id) === String(driveId))
  useEffect(() => {
    let active = true
    if (!workspace.loading && driveId) {
      setLoading(true)
      setError('')
      workspace.loadApplicants(driveId).then(value => { if (active) setApplicants(value || []) })
        .catch(requestError => { if (active) setError(errorText(requestError)) })
        .finally(() => { if (active) setLoading(false) })
    }
    return () => { active = false }
  }, [driveId, workspace.loading, workspace.loadApplicants])
  if (auth.user.status !== 'approved') return <CompanyApprovalNotice user={auth.user} />
  if (workspace.loading || loading) return <LoadingState label="Loading drive applicants" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.loadDrives().catch(() => {})} />
  if (error) return <ErrorState title="Applicants could not load" message={error} onRetry={() => { setLoading(true); setError(''); workspace.loadApplicants(driveId).then(value => setApplicants(value || [])).catch(requestError => setError(errorText(requestError))).finally(() => setLoading(false)) }} />
  if (!drive) return <div className="panel"><h1 className="h4">Drive unavailable</h1><p className="text-secondary">This drive may have been removed or may not belong to this company.</p><Link to="/company/drives">Back to your drives</Link></div>
  async function update(studentId, status, time) {
    if (await workspace.updateApplicant(drive.id, studentId, status, time)) {
      try {
        const refreshed = await workspace.loadApplicants(drive.id)
        setApplicants(refreshed || [])
      } catch (requestError) { setError(errorText(requestError)) }
    }
  }
  async function bulkUpdate(status) {
    if (await workspace.bulkUpdateApplicants(drive.id, selected, status)) {
      setApplicants(await workspace.loadApplicants(drive.id) || [])
      setSelected([])
    }
  }
  const actionableIds = applicants.filter(student => student.status === 'applied').map(student => student.student_id)
  function toggleSelected(studentId) {
    setSelected(current => current.includes(studentId) ? current.filter(id => id !== studentId) : [...current, studentId])
  }
  return <section><SectionTitle eyebrow="JOB APPLICATIONS" title={`Applicants · ${drive.title}`} detail="Review candidates and update their application status." action={<Link className="btn btn-outline-secondary rounded-pill" to="/company/drives">All drives</Link>} />
    <div className="panel"><div className="panel-heading"><div><div className="auth-kicker">CANDIDATE PIPELINE</div><h2>{applicants.length} applicants</h2></div><button className="btn btn-outline-secondary rounded-pill" onClick={() => workspace.downloadApplicants(drive.id)}>Export CSV</button></div>
      <div className="d-flex flex-wrap align-items-center gap-2 mb-3"><label className="form-check d-flex align-items-center gap-2 mb-0"><input className="form-check-input" type="checkbox" aria-label="Select all applicants eligible for bulk action" checked={actionableIds.length > 0 && actionableIds.every(id => selected.includes(id))} onChange={event => setSelected(event.target.checked ? actionableIds : [])} disabled={!actionableIds.length} />Select applied applicants</label><button className="btn btn-sm btn-outline-primary rounded-pill" disabled={!selected.length} onClick={() => bulkUpdate('shortlisted')}>Shortlist selected ({selected.length})</button><button className="btn btn-sm btn-outline-danger rounded-pill" disabled={!selected.length} onClick={() => bulkUpdate('rejected')}>Reject selected</button></div>
      <div className="table-responsive" tabIndex={0} aria-label="Applicants table; scroll horizontally to see all columns"><table className="table portal-table align-middle"><thead><tr><th scope="col">Select</th><th>Candidate</th><th>Academic profile</th><th>Status</th><th>Actions</th></tr></thead><tbody>{applicants.map(student => <ApplicantRow key={student.student_id} student={student} selected={selected.includes(student.student_id)} onSelect={() => toggleSelected(student.student_id)} onUpdate={update} onResume={studentId => workspace.downloadResume(drive.id, studentId)} />)}</tbody></table>{applicants.length === 0 && <EmptyList title="No applicants so far" detail="Applications will show here when students apply." />}</div>
    </div>
  </section>
}
