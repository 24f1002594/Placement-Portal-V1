import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EmptyList, LoadingState, SectionTitle, StatusPill } from '../../components/ui/PortalUI'
import StudentApplicationsTable from './StudentApplicationsTable'
import StudentProfileCard from './StudentProfileCard'
import StudentResumePanel from './StudentResumePanel'
import StudentReportsPanel from './StudentReportsPanel'
import StudentDriveList from './StudentDriveList'
import useStudentWorkspace from './useStudentWorkspace'
import { useAuth } from '../auth/AuthContext'
import { errorText } from '../../shared/api'
import { applyToDrive, getStudentDrive, respondToStudentOffer, withdrawStudentApplication } from '../../services/studentService'
import { dateLabel } from '../../utils/format'
import { evaluateDriveEligibility } from '../../utils/eligibility'

export function StudentProfilePage() {
  const auth = useAuth()
  return <StudentProfileCard user={auth.user} token={auth.token} refreshUser={auth.refreshUser} setNotice={auth.setNotice} standalone />
}

export function StudentResumePage() {
  const { user, token, setNotice, refreshUser } = useAuth()
  return <section><SectionTitle eyebrow="RESUME MANAGEMENT" title="Your resume" detail="Upload a PDF or Word resume for your applications. You can also analyze a copy with the ATS screener; scoring does not save the submitted text." /><div className="panel"><StudentResumePanel token={token} filename={user.resume_filename} setNotice={setNotice} onUploaded={refreshUser} /><p className="small text-secondary mb-0">Uploaded resumes are only available to recruiters reviewing your application for their drive.</p><Link className="btn btn-outline-primary rounded-pill mt-3" to="/ats">Open ATS resume analysis</Link></div></section>
}

export function StudentReportsPage() {
  const { token, setNotice } = useAuth()
  return <StudentReportsPanel token={token} setNotice={setNotice} standalone />
}

export function StudentJobsPage() {
  const auth = useAuth()
  const { drives, applications, saved, loading, reload, toggleSaved } = useStudentWorkspace(auth.token, auth.setNotice)
  async function apply(driveId) {
    try { await applyToDrive(auth.token, driveId); await reload(); auth.setNotice('Your application was submitted.') }
    catch (error) { auth.setNotice(errorText(error)) }
  }
  if (loading) return <LoadingState label="Loading placement drives" />
  return <section><SectionTitle eyebrow="JOB LISTINGS" title="Placement drives" detail="Browse current drives and see whether you meet the listed CGPA, branch, and graduation-year criteria." /><StudentDriveList drives={drives} applications={applications} saved={saved} user={auth.user} onApply={apply} onToggleSaved={toggleSaved} /></section>
}

export function StudentSavedPage() {
  const auth = useAuth()
  const { applications, saved, loading, toggleSaved } = useStudentWorkspace(auth.token, auth.setNotice)
  if (loading) return <LoadingState label="Loading saved drives" />
  async function apply(driveId) {
    try { await applyToDrive(auth.token, driveId); auth.setNotice('Your application was submitted.') }
    catch (error) { auth.setNotice(errorText(error)) }
  }
  return <section><SectionTitle eyebrow="YOUR COLLECTION" title="Saved opportunities" detail="Keep promising placement drives together and return to them when you are ready." /><StudentDriveList drives={saved} applications={applications} saved={saved} user={auth.user} onApply={apply} onToggleSaved={toggleSaved} /></section>
}

export function StudentApplicationsPage() {
  const auth = useAuth()
  const { applications, loading, reload } = useStudentWorkspace(auth.token, auth.setNotice)
  if (loading) return <LoadingState label="Loading your applications" />
  async function withdraw(driveId) {
    try { await withdrawStudentApplication(auth.token, driveId); await reload(); auth.setNotice('Your application was withdrawn.') }
    catch (error) { auth.setNotice(errorText(error)) }
  }
  async function respond(driveId, choice) {
    try { await respondToStudentOffer(auth.token, driveId, choice); await reload(); auth.setNotice(choice === 'accept' ? 'Offer accepted.' : 'Offer declined.') }
    catch (error) { auth.setNotice(errorText(error)) }
  }
  return <section><SectionTitle eyebrow="APPLICATION TRACKING" title="Your applications" detail="Track application and interview status for each placement drive." /><StudentApplicationsTable applications={applications} onWithdraw={withdraw} onRespond={respond} /></section>
}

export function StudentJobDetailsPage() {
  const { driveId } = useParams()
  const auth = useAuth()
  const [drive, setDrive] = useState(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const { drives, applications, reload } = useStudentWorkspace(auth.token, auth.setNotice)
  useEffect(() => {
    let active = true
    setLoading(true)
    getStudentDrive(auth.token, driveId).then(value => { if (active) setDrive(value) })
      .catch(error => { if (active) setLoadError(errorText(error)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [auth.token, driveId])
  if (loading) return <LoadingState label="Loading placement drive" />
  if (!drive) return <div className="panel"><h1 className="h4">Drive unavailable</h1><p className="text-secondary">{loadError || 'This drive is not available.'}</p><Link to="/student/jobs">Back to job listings</Link></div>
  const applied = applications.some(item => item.drive_id === driveId)
  const eligibility = evaluateDriveEligibility(auth.user, drive)
  const related = drives.filter(item => String(item.id) !== String(driveId) && (item.company_name === drive.company_name || (drive.preference || '').split(/[,;\s]+/).filter(Boolean).some(term => (item.preference || '').toLowerCase().includes(term.toLowerCase())))).slice(0, 3)
  async function apply() {
    try { await applyToDrive(auth.token, driveId); await reload(); auth.setNotice('Your application was submitted.') }
    catch (error) { auth.setNotice(errorText(error)) }
  }
  return <section><SectionTitle eyebrow="JOB DETAILS" title={drive.title} detail={drive.company_name} action={<Link className="btn btn-outline-secondary rounded-pill" to="/student/jobs">All drives</Link>} />
    <div className="panel"><p>{drive.desc || drive.preference}</p><dl className="profile-data"><div><dt>CTC</dt><dd>{drive.ctc} LPA</dd></div><div><dt>Minimum CGPA</dt><dd>{drive.min_cgpa}</dd></div><div><dt>Eligible branches</dt><dd>{drive.eligible_branches}</dd></div><div><dt>Graduation years</dt><dd>{drive.eligible_years}</dd></div><div><dt>Drive date</dt><dd>{dateLabel(drive.drive_date)}</dd></div><div><dt>Application deadline</dt><dd>{dateLabel(drive.deadline)}</dd></div></dl>
      <div className="alert alert-light border mt-3" role="status">Eligibility check: {eligibility.eligible ? 'Your profile meets the listed criteria.' : 'Your profile does not meet all listed criteria.'} Final eligibility is checked again by the server when you apply.</div>
      {applied ? <StatusPill status="applied" /> : eligibility.eligible ? <button className="btn btn-primary rounded-pill" onClick={apply}>Apply to this drive</button> : <button className="btn btn-outline-secondary rounded-pill" disabled>Not eligible</button>}
    </div>
    {related.length > 0 && <section className="mt-4" aria-labelledby="related-opportunities"><div className="section-title"><div className="auth-kicker">MORE TO EXPLORE</div><h2 id="related-opportunities">Related opportunities</h2><p>Other drives from this company or with overlapping role skills.</p></div><div className="drive-list student-drive-grid">{related.map(item => <article className="drive-card student-drive-card" key={item.id}><div className="student-drive-cover"><img className="student-drive-cover-image" src="/covers/opportunity-campus.webp" alt="" width="1600" height="534" loading="lazy" /><span className="student-drive-cover-shade" aria-hidden="true" /><div className="company-avatar">{(item.company_name || 'C').slice(0, 1).toUpperCase()}</div><span>{item.company_name}</span></div><div className="drive-main"><h3><Link to={`/student/jobs/${encodeURIComponent(item.id)}`}>{item.title}</Link></h3><p>{item.preference || 'Explore this placement opportunity.'}</p><div className="drive-meta"><span>{item.ctc} LPA</span><span>Apply by {dateLabel(item.deadline)}</span></div></div></article>)}</div></section>}
  </section>
}
