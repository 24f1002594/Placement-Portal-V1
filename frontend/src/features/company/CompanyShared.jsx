import { useState } from 'react'
import { Field, EmptyList, StatusPill } from '../../components/ui/PortalUI'
import { dateLabel } from '../../utils/format'
import { blankDrive } from './useCompanyWorkspace'

export function CompanyApprovalNotice({ user }) {
  return <div className="approval-state"><div className="approval-icon">◷</div><div className="auth-kicker">COMPANY REGISTRATION</div><h1>{user.status === 'flagged' ? 'Account access is paused' : 'Your company is awaiting approval'}</h1><p>{user.status === 'flagged' ? 'Contact the institute placement cell for assistance.' : 'The placement cell will review your company profile. Drive creation becomes available after approval.'}</p><div className="approval-meta">{user.name} <span>·</span> {user.email}</div></div>
}

export function CompanyDriveForm({ onSubmit, initialValues = blankDrive, submitLabel = 'Submit for approval' }) {
  const [values, setValues] = useState(initialValues)
  const [saving, setSaving] = useState(false)
  const utcDateOffset = days => {
    const date = new Date()
    date.setUTCHours(0, 0, 0, 0)
    date.setUTCDate(date.getUTCDate() + days)
    return date.toISOString().slice(0, 10)
  }
  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    if (await onSubmit(values)) setValues(initialValues === blankDrive ? blankDrive : values)
    setSaving(false)
  }
  return <div className="panel create-drive-panel"><div className="panel-heading"><div><div className="auth-kicker">NEW OPPORTUNITY</div><h2>Placement drive details</h2></div></div>
    <form onSubmit={submit}><div className="row g-3"><Field label="Job title" value={values.title} onChange={v => setValues({ ...values, title: v })} required /><Field label="CTC (LPA)" type="number" min="0.1" step=".1" value={values.ctc} onChange={v => setValues({ ...values, ctc: v })} required /><div className="col-12"><label className="form-label">Job description<textarea className="form-control" rows="3" value={values.desc} onChange={e => setValues({ ...values, desc: e.target.value })} required /></label></div><Field label="Skills / preferences" value={values.pref} onChange={v => setValues({ ...values, pref: v })} /><Field label="Minimum CGPA" type="number" min="4" max="10" step=".01" value={values.min_cgpa} onChange={v => setValues({ ...values, min_cgpa: v })} required /><Field label="Eligible branches (comma separated or All)" value={values.eligible_branches} onChange={v => setValues({ ...values, eligible_branches: v })} required /><Field label="Graduation years (comma separated or All)" value={values.eligible_years} onChange={v => setValues({ ...values, eligible_years: v })} required /><Field label="Placement drive date" type="date" min={utcDateOffset(0)} value={values.drive_date} onChange={v => setValues({ ...values, drive_date: v })} required /><Field label="Application deadline" type="date" min={utcDateOffset(1)} value={values.deadline} onChange={v => setValues({ ...values, deadline: v })} required /></div><button className="btn btn-primary rounded-pill mt-3" disabled={saving}>{saving ? 'Saving…' : submitLabel}</button></form>
  </div>
}

export function CompanyDriveList({ drives, onViewApplicants, onEdit, onClose }) {
  return <div className="panel"><div className="panel-heading"><div><div className="auth-kicker">RECRUITMENT</div><h2>Your placement drives</h2></div><span className="count-pill">{drives.length} total</span></div><div className="drive-list">{drives.map(drive => <article className="drive-card" key={drive.id}><div className="company-avatar">↗</div><div className="drive-main"><div className="d-flex flex-wrap align-items-center gap-2"><h3>{drive.title}</h3><StatusPill status={drive.status} /></div><p>{drive.desc}</p><div className="drive-meta"><span>Drive date {dateLabel(drive.drive_date)}</span><span>Deadline {dateLabel(drive.deadline)}</span><span>{drive.applicant_count || 0} applicants</span><span>CTC {drive.ctc} LPA</span></div></div>{drive.status === 'approved' && <><button className="btn btn-sm btn-outline-primary rounded-pill" onClick={() => onViewApplicants(drive)}>View applicants</button><button className="btn btn-sm btn-outline-danger rounded-pill" onClick={() => { if (window.confirm(`Close applications for ${drive.title}? Students will no longer be able to apply.`)) onClose(drive.id) }}>Close drive</button></>}{drive.status === 'unapproved' && <button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => onEdit(drive)}>Edit draft</button>}</article>)}{drives.length === 0 && <EmptyList title="No drives created yet" detail="Create your first drive after company approval." />}</div></div>
}

export function ApplicantRow({ student, onUpdate, onResume, selected = false, onSelect }) {
  const [time, setTime] = useState('')
  return <tr><td><input type="checkbox" className="form-check-input" aria-label={`Select ${student.name}`} checked={selected} disabled={student.status !== 'applied'} onChange={onSelect} /></td><td><strong>{student.name}</strong><small>{student.student_id}</small></td><td>{student.degree} · {student.branch || '—'}<small>CGPA {student.cgpa} · Class of {student.graduation_year || '—'}</small></td><td><StatusPill status={student.status} />{student.time && <small>{new Date(student.time).toLocaleString()}</small>}</td><td><div className="table-actions">{student.resume_filename && <button className="btn btn-sm btn-outline-secondary" onClick={() => onResume(student.student_id)}>Resume</button>}{student.status === 'applied' && <button className="btn btn-sm btn-outline-primary" onClick={() => onUpdate(student.student_id, 'shortlisted')}>Shortlist</button>}{student.status === 'shortlisted' && <><input aria-label="Interview date and time" type="datetime-local" value={time} onChange={e => setTime(e.target.value)} /><button className="btn btn-sm btn-outline-primary" disabled={!time} onClick={() => onUpdate(student.student_id, 'scheduled', new Date(time).toISOString())}>Schedule</button></>}{student.status === 'scheduled' && <><button className="btn btn-sm btn-success" onClick={() => onUpdate(student.student_id, 'selected')}>Select</button><button className="btn btn-sm btn-outline-primary" onClick={() => onUpdate(student.student_id, 'offered')}>Send offer</button></>}{['applied', 'shortlisted', 'scheduled'].includes(student.status) && <button className="btn btn-sm btn-outline-danger" onClick={() => onUpdate(student.student_id, 'rejected')}>Reject</button>}</div></td></tr>
}
