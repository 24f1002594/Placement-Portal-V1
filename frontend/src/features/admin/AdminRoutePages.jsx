import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyList, ErrorState, LoadingState, PaginationControl, SectionTitle, StatCard, StatusPill } from '../../components/ui/PortalUI'
import { useAuth } from '../auth/AuthContext'
import useAdminWorkspace from './useAdminWorkspace'
import { dateLabel } from '../../utils/format'
import api, { errorText, tokenHeaders } from '../../shared/api'

function useWorkspace(resource = 'all') {
  const auth = useAuth()
  return { auth, workspace: useAdminWorkspace(auth.token, auth.setNotice, resource) }
}

export default function AdminOverviewPage() {
  const { auth, workspace } = useWorkspace()
  const [announcement, setAnnouncement] = useState({ title: '', message: '' })
  const [sending, setSending] = useState(false)
  if (workspace.loading) return <LoadingState label="Loading placement administration data" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.load().catch(() => {})} />
  async function sendAnnouncement(event) {
    event.preventDefault()
    setSending(true)
    try {
      const { data } = await api.post('/admin/announcements', announcement, { headers: tokenHeaders(auth.token) })
      auth.setNotice(`Announcement sent to ${data.recipients} users.`)
      setAnnouncement({ title: '', message: '' })
    } catch (error) { auth.setNotice(errorText(error)) }
    finally { setSending(false) }
  }
  return <section><SectionTitle eyebrow="INSTITUTE WORKSPACE" title="Placement overview" detail="Review registrations, approve recruitment drives, and support students." />
    <div className="row g-3 mb-4"><div className="col-sm-6 col-xl-3"><StatCard label="Students" value={auth.user.student_count} icon="♙" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Companies" value={auth.user.company_count} icon="▦" tone="green" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Placement drives" value={auth.user.drive_count} icon="↗" tone="violet" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Applications" value={workspace.pagination.applications?.total} icon="▤" tone="amber" /></div></div>
    <div className="row g-3">{[['Companies', '/admin/companies', workspace.pagination.companies?.total, 'Review registrations and company access.'], ['Students', '/admin/students', workspace.pagination.students?.total, 'Search the student directory and manage access.'], ['Placement drives', '/admin/drives', workspace.pagination.drives?.total, 'Review submitted drives and approvals.'], ['Applications', '/admin/applications', workspace.pagination.applications?.total, 'Review current placement activity.']].map(([title, href, count, detail]) => <div className="col-sm-6 col-xl-3" key={href}><Link className="panel admin-link-card text-decoration-none" to={href}><small className="auth-kicker">MANAGE</small><h2>{title}</h2><strong>{count ?? 0}</strong><p className="text-secondary mb-0">{detail}</p></Link></div>)}</div>
    <div className="d-flex gap-2 mt-4 mb-4"><Link className="btn btn-outline-secondary rounded-pill" to="/analytics/admin">Placement analytics</Link></div>
    <div className="panel"><div className="panel-heading"><div><div className="auth-kicker">INSTITUTE UPDATES</div><h2>Send an announcement</h2></div></div><form onSubmit={sendAnnouncement} className="d-grid gap-3"><label className="form-label">Title<input className="form-control mt-1" value={announcement.title} maxLength={160} onChange={event => setAnnouncement({ ...announcement, title: event.target.value })} required /></label><label className="form-label">Message<textarea className="form-control mt-1" rows={3} maxLength={1000} value={announcement.message} onChange={event => setAnnouncement({ ...announcement, message: event.target.value })} required /></label><button className="btn btn-primary rounded-pill justify-self-start" disabled={sending}>{sending ? 'Sending…' : 'Send to students and companies'}</button></form></div>
  </section>
}

export function AdminCompaniesPage() {
  const { workspace } = useWorkspace('companies')
  const companies = workspace.companies
  if (workspace.loading) return <LoadingState label="Loading company registrations" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.load().catch(() => {})} />
  return <section><SectionTitle eyebrow="COMPANY MANAGEMENT" title="Company registrations" detail="Approve, reject, restore, or deactivate company accounts." action={<Link className="btn btn-outline-secondary rounded-pill" to="/admin">Overview</Link>} />
    <div className="panel"><input className="form-control search-input" aria-label="Search companies" placeholder="Search companies or emails" value={workspace.search} onChange={e => workspace.setSearch(e.target.value)} /><div className="admin-list">{companies.map(company => <div className="admin-row" key={company.id}><div className="company-avatar">{company.name.slice(0, 1)}</div><div className="admin-row-main"><strong>{company.name}</strong><small>{company.email} · {company.website}</small></div><StatusPill status={company.status} /><div className="table-actions">{company.status === 'unapproved' && <><button className="btn btn-sm btn-outline-success" onClick={() => workspace.action(`/admin/approve_company/${company.id}`)}>Approve</button><button className="btn btn-sm btn-outline-danger" onClick={() => workspace.action(`/admin/reject_company/${company.id}`)}>Reject</button></>}{['flagged', 'rejected'].includes(company.status) && <button className="btn btn-sm btn-outline-success" onClick={() => workspace.action(`/admin/approve_company/${company.id}`)}>Restore</button>}{company.status === 'approved' && <button className="btn btn-sm btn-outline-danger" onClick={() => workspace.action(`/admin/block_company/${company.id}`)}>Deactivate</button>}</div></div>)}{companies.length === 0 && <EmptyList title="No companies found" detail={workspace.search ? 'No companies match this search.' : 'Company registrations will appear here.'} action={workspace.search ? () => workspace.setSearch('') : undefined} />}<PaginationControl {...workspace.pagination.companies} onPage={workspace.setPage} /></div></div>
  </section>
}

export function AdminStudentsPage() {
  const { workspace } = useWorkspace('students')
  const students = workspace.students
  if (workspace.loading) return <LoadingState label="Loading student directory" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.load().catch(() => {})} />
  return <section><SectionTitle eyebrow="USER MANAGEMENT" title="Students" detail="Search student records and manage portal access." action={<Link className="btn btn-outline-secondary rounded-pill" to="/admin">Overview</Link>} />
    <div className="panel"><input className="form-control search-input" aria-label="Search students" placeholder="Search by name, ID or email" value={workspace.search} onChange={e => workspace.setSearch(e.target.value)} /><div className="admin-list">{students.map(student => <div className="admin-row" key={student.id}><div className="profile-avatar small-avatar">{student.name.slice(0, 1)}</div><div className="admin-row-main"><strong>{student.name}</strong><small>{student.id} · {student.degree} · CGPA {student.cgpa ?? '—'}</small></div><span className={`status-badge ${student.status ? 'status-closed' : 'status-approved'}`}>{student.status ? 'Inactive' : 'Active'}</span><button className={`btn btn-sm ${student.status ? 'btn-outline-success' : 'btn-outline-danger'}`} onClick={() => workspace.action(`/admin/flag_student/${student.id}`, { flag: !student.status })}>{student.status ? 'Reactivate' : 'Deactivate'}</button></div>)}{students.length === 0 && <EmptyList title="No students found" detail={workspace.search ? 'No students match this search.' : 'Student records will appear here.'} action={workspace.search ? () => workspace.setSearch('') : undefined} />}<PaginationControl {...workspace.pagination.students} onPage={workspace.setPage} /></div></div>
  </section>
}

export function AdminDrivesPage() {
  const { workspace } = useWorkspace('drives')
  const drives = workspace.drives
  if (workspace.loading) return <LoadingState label="Loading placement drives" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.load().catch(() => {})} />
  return <section><SectionTitle eyebrow="PLACEMENT MANAGEMENT" title="Placement drives" detail="Review drives submitted by approved companies." action={<Link className="btn btn-outline-secondary rounded-pill" to="/admin">Overview</Link>} />
    <div className="panel"><input className="form-control search-input" aria-label="Search drives" placeholder="Search by role or company ID" value={workspace.search} onChange={e => workspace.setSearch(e.target.value)} /><div className="admin-list">{drives.map(drive => <div className="admin-row" key={drive.id}><div className="company-avatar">↗</div><div className="admin-row-main"><strong>{drive.title}</strong><small>{drive.company_id} · Deadline {dateLabel(drive.deadline)}</small></div><StatusPill status={drive.status} />{drive.status === 'unapproved' && <div className="table-actions"><button className="btn btn-sm btn-outline-success" onClick={() => workspace.action(`/admin/verify_drive/${drive.id}`, { status: 'approved' })}>Approve</button><button className="btn btn-sm btn-outline-danger" onClick={() => workspace.action(`/admin/verify_drive/${drive.id}`, { status: 'rejected' })}>Reject</button></div>}</div>)}{drives.length === 0 && <EmptyList title="No drives found" detail={workspace.search ? 'No drives match this search.' : 'Drives submitted by approved companies will appear here.'} action={workspace.search ? () => workspace.setSearch('') : undefined} />}<PaginationControl {...workspace.pagination.drives} onPage={workspace.setPage} /></div></div>
  </section>
}

export function AdminApplicationsPage() {
  const { workspace } = useWorkspace('applications')
  if (workspace.loading) return <LoadingState label="Loading placement applications" />
  if (workspace.error) return <ErrorState message={workspace.error} onRetry={() => workspace.load().catch(() => {})} />
  return <section><SectionTitle eyebrow="APPLICATION TRACKING" title="Applications" detail="Review application status across current placement drives." action={<Link className="btn btn-outline-secondary rounded-pill" to="/admin">Overview</Link>} />
    <div className="panel"><input className="form-control search-input" aria-label="Search applications" placeholder="Search student or drive ID" value={workspace.search} onChange={e => workspace.setSearch(e.target.value)} /><div className="table-responsive" tabIndex={0} aria-label="Applications table; scroll horizontally to see all columns"><table className="table portal-table align-middle"><thead><tr><th>Student / drive</th><th>Updated</th><th>Status</th></tr></thead><tbody>{workspace.applications.map(application => <tr key={`${application.student_id}-${application.drive_id}`}><td><strong>{application.student_id}</strong><small>{application.drive_id}</small></td><td>{dateLabel(application.updated)}</td><td><StatusPill status={application.status} /></td></tr>)}</tbody></table>{workspace.applications.length === 0 && <EmptyList title="No applications found" detail={workspace.search ? 'No applications match this search.' : 'Applications will appear here when students apply.'} action={workspace.search ? () => workspace.setSearch('') : undefined} />}</div><PaginationControl {...workspace.pagination.applications} onPage={workspace.setPage} /></div>
  </section>
}
