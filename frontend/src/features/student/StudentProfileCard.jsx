import { useEffect, useState } from 'react'
import { errorText } from '../../shared/api'
import { updateStudentProfile } from '../../services/studentService'
import { SectionTitle } from '../../components/ui/PortalUI'
import StudentResumePanel from './StudentResumePanel'

export default function StudentProfileCard({ user, token, refreshUser, setNotice, standalone = false }) {
  const [editing, setEditing] = useState(false)
  const [profile, setProfile] = useState(user)
  useEffect(() => setProfile(user), [user])
  async function save(event) {
    event.preventDefault()
    try {
      await updateStudentProfile(token, profile)
      setEditing(false)
      await refreshUser()
      setNotice('Profile updated.')
    } catch (error) { setNotice(errorText(error)) }
  }

  return <section>
    {standalone && <SectionTitle eyebrow="STUDENT PROFILE" title="Your profile" detail="Keep your academic details up to date for placement eligibility checks." />}
    <div className="panel profile-panel">
      <div className="panel-heading"><div><div className="auth-kicker">YOUR PROFILE</div><h2>Student details</h2></div><button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => setEditing(value => !value)}>{editing ? 'Cancel' : 'Edit profile'}</button></div>
      {editing ? <form onSubmit={save} className="d-grid gap-3">
        <label className="form-label mb-0" htmlFor="profile-name">Name<input id="profile-name" className="form-control mt-1" value={profile.name || ''} onChange={e => setProfile({ ...profile, name: e.target.value })} required /></label>
        <label className="form-label mb-0" htmlFor="profile-degree">Degree<input id="profile-degree" className="form-control mt-1" value={profile.degree || ''} onChange={e => setProfile({ ...profile, degree: e.target.value })} required /></label>
        <label className="form-label mb-0" htmlFor="profile-branch">Branch<input id="profile-branch" className="form-control mt-1" value={profile.branch || ''} onChange={e => setProfile({ ...profile, branch: e.target.value })} required /></label>
        <div className="row g-2"><label className="col-6 form-label mb-0" htmlFor="profile-cgpa">CGPA<input id="profile-cgpa" type="number" min="4" max="10" step=".01" className="form-control mt-1" value={profile.cgpa || ''} onChange={e => setProfile({ ...profile, cgpa: e.target.value })} required /></label><label className="col-6 form-label mb-0" htmlFor="profile-graduation">Graduation year<input id="profile-graduation" type="number" min="2000" max="2100" className="form-control mt-1" value={profile.graduation_year || ''} onChange={e => setProfile({ ...profile, graduation_year: e.target.value })} required /></label></div>
        <label className="form-label mb-0" htmlFor="profile-resume-summary">Resume summary<textarea id="profile-resume-summary" className="form-control mt-1" rows="4" value={profile.resume || ''} onChange={e => setProfile({ ...profile, resume: e.target.value })} /></label>
        <button className="btn btn-primary rounded-pill">Save profile</button>
      </form> : <><div className="profile-avatar">{(user.name || 'S').slice(0, 1).toUpperCase()}</div><h3 className="profile-name">{user.name}</h3><p className="text-secondary">{user.email}</p><dl className="profile-data"><div><dt>Student ID</dt><dd>{user.id}</dd></div><div><dt>Programme</dt><dd>{user.degree}</dd></div><div><dt>Branch</dt><dd>{user.branch || 'Add your branch'}</dd></div><div><dt>CGPA</dt><dd>{user.cgpa}</dd></div><div><dt>Graduation</dt><dd>{user.graduation_year || '—'}</dd></div></dl></>}
      <StudentResumePanel token={token} filename={user.resume_filename} setNotice={setNotice} onUploaded={refreshUser} />
    </div>
  </section>
}
