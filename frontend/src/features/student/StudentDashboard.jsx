import { useCallback } from 'react'
import { errorText } from '../../shared/api'
import { applyToDrive } from '../../services/studentService'
import { SectionTitle, StatCard, LoadingState } from '../../components/ui/PortalUI'
import StudentApplicationsTable from './StudentApplicationsTable'
import StudentDriveList from './StudentDriveList'
import StudentProfileCard from './StudentProfileCard'
import StudentReportsPanel from './StudentReportsPanel'
import useStudentWorkspace from './useStudentWorkspace'

export default function StudentDashboard({ token, user, refreshUser, setNotice }) {
  const { drives, applications, loading, reload } = useStudentWorkspace(token, setNotice)
  const apply = useCallback(async driveId => {
    try { await applyToDrive(token, driveId); await reload(); setNotice('Your application was submitted.') }
    catch (error) { setNotice(errorText(error)) }
  }, [token, reload, setNotice])

  if (user.status) return <div className="empty-state"><div className="empty-icon">!</div><h2>Account access is paused</h2><p>Contact your institute placement office for assistance.</p></div>
  if (loading) return <LoadingState label="Loading student workspace" />
  const shortlisted = applications.filter(item => ['shortlisted', 'scheduled', 'selected'].includes(item.status)).length
  const selected = applications.filter(item => item.status === 'selected').length
  return <section>
    <SectionTitle eyebrow="STUDENT WORKSPACE" title={`Welcome, ${user.name?.split(' ')[0] || 'student'}.`} detail="Find a role that fits your goals and keep your applications in view." />
    <div className="row g-3 mb-4"><div className="col-sm-6 col-xl-3"><StatCard label="Open drives" value={drives.length} icon="↗" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Applications" value={applications.length} icon="▤" tone="green" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Shortlisted" value={shortlisted} icon="✓" tone="violet" /></div><div className="col-sm-6 col-xl-3"><StatCard label="Selected" value={selected} icon="★" tone="amber" /></div></div>
    <div className="row g-4 align-items-start"><div className="col-xl-4"><StudentProfileCard user={user} token={token} refreshUser={refreshUser} setNotice={setNotice} /></div><div className="col-xl-8"><StudentDriveList drives={drives} applications={applications} user={user} onApply={apply} /><StudentApplicationsTable applications={applications} /><div className="mt-4"><StudentReportsPanel token={token} setNotice={setNotice} /></div></div></div>
  </section>
}
