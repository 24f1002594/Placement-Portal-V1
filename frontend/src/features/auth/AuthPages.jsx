import { useState } from 'react'
import { Field } from '../../components/ui/PortalUI'
import { useSearchParams, Link } from 'react-router-dom'
import { confirmPasswordReset, requestPasswordReset } from '../../services/authService'
import { errorText } from '../../shared/api'

export function LoginPage({ onLogin, onRegister, loading }) {
  const [form, setForm] = useState({ email: '', password: '' })
  return <section className="auth-wrap"><div className="auth-card card border-0 shadow-sm">
    <div className="auth-kicker">WELCOME BACK</div><h1>Sign in to your account</h1><p>Continue to your placement dashboard.</p>
    <form onSubmit={(event) => { event.preventDefault(); onLogin(form) }}>
      <label className="form-label" htmlFor="login-email">Email address</label><input id="login-email" type="email" className="form-control form-control-lg mb-3" autoComplete="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} required />
      <label className="form-label" htmlFor="login-password">Password</label><input id="login-password" type="password" className="form-control form-control-lg mb-4" autoComplete="current-password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} required />
      <button className="btn btn-primary btn-lg w-100 rounded-pill" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
    </form>
    <div className="auth-note"><Link to="/forgot-password">Forgot password?</Link><br />Students and companies can <button className="inline-button" onClick={onRegister}>create an account</button>. Admin accounts are provided by the institute.</div>
  </div></section>
}

export function PasswordResetPage() {
  const [params] = useSearchParams()
  const token = params.get('token') || ''
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault()
    setBusy(true); setError(''); setNotice('')
    try {
      if (token) {
        const response = await confirmPasswordReset(token, password)
        setNotice(response.data.message)
      } else {
        const response = await requestPasswordReset(email)
        setNotice(response.data.message)
      }
    } catch (requestError) { setError(errorText(requestError)) }
    finally { setBusy(false) }
  }
  return <section className="auth-wrap"><div className="auth-card card border-0 shadow-sm">
    <div className="auth-kicker">ACCOUNT RECOVERY</div><h1>{token ? 'Choose a new password' : 'Reset your password'}</h1><p>{token ? 'Set a new password for your account.' : 'We will email a one-time reset link if an account matches.'}</p>
    {notice && <div className="alert alert-success" role="status">{notice}</div>}{error && <div className="alert alert-danger" role="alert">{error}</div>}
    <form onSubmit={submit}>{token ? <><label className="form-label" htmlFor="reset-password">New password</label><input id="reset-password" className="form-control form-control-lg mb-3" type="password" minLength="8" autoComplete="new-password" required value={password} onChange={event => setPassword(event.target.value)} /></> : <><label className="form-label" htmlFor="reset-email">Email address</label><input id="reset-email" className="form-control form-control-lg mb-3" type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} /></>}
      <button className="btn btn-primary btn-lg w-100 rounded-pill" disabled={busy}>{busy ? 'Please wait…' : token ? 'Update password' : 'Send reset link'}</button>
    </form><div className="auth-note"><Link to="/login">Back to sign in</Link></div>
  </div></section>
}

export function RegisterPage({ onRegister, onLogin, loading }) {
  const [role, setRole] = useState('student')
  const [student, setStudent] = useState({ name: '', email: '', password: '', degree: '', branch: '', graduation_year: new Date().getFullYear() + 1, cgpa: '', gender: true, resume: '' })
  const [company, setCompany] = useState({ name: '', email: '', password: '', website: '', poc: '' })
  const values = role === 'student' ? student : company
  const update = (key, value) => role === 'student' ? setStudent({ ...student, [key]: value }) : setCompany({ ...company, [key]: value })
  return <section className="auth-wrap"><div className="auth-card card border-0 shadow-sm auth-wide">
    <div className="auth-kicker">JOIN THE PORTAL</div><h1>Create your account</h1><p>Register as a student or a company. Institute admins are provisioned separately.</p>
    <div className="role-switch mb-4" role="group" aria-label="Choose account type"><button className={role === 'student' ? 'active' : ''} aria-pressed={role === 'student'} onClick={() => setRole('student')} type="button">Student</button><button className={role === 'company' ? 'active' : ''} aria-pressed={role === 'company'} onClick={() => setRole('company')} type="button">Company</button></div>
    <form onSubmit={event => { event.preventDefault(); onRegister(role, values) }}>
      <div className="row g-3">
        {role === 'student' ? <>
          <Field label="Full name" value={student.name} onChange={v => update('name', v)} required />
          <Field label="Email address" type="email" value={student.email} onChange={v => update('email', v)} required />
          <Field label="Password" type="password" value={student.password} onChange={v => update('password', v)} minLength="8" required />
          <Field label="Degree / programme" value={student.degree} onChange={v => update('degree', v)} placeholder="B.Tech" required />
          <Field label="Branch" value={student.branch} onChange={v => update('branch', v)} placeholder="Computer Science" required />
          <Field label="Graduation year" type="number" min="2000" max="2100" value={student.graduation_year} onChange={v => update('graduation_year', v)} required />
          <Field label="CGPA (4.0 to 10.0)" type="number" min="4" max="10" step="0.01" value={student.cgpa} onChange={v => update('cgpa', v)} required />
          <div className="col-md-6"><label className="form-label" htmlFor="student-gender">Gender</label><select id="student-gender" className="form-select" value={String(student.gender)} onChange={e => update('gender', e.target.value === 'true')}><option value="true">Male</option><option value="false">Female</option></select></div>
          <div className="col-12"><label className="form-label" htmlFor="student-resume-summary">Resume summary <span className="text-secondary">(optional)</span></label><textarea id="student-resume-summary" className="form-control" rows="3" value={student.resume} onChange={e => update('resume', e.target.value)} placeholder="Skills, projects, experience…" /></div>
        </> : <>
          <Field label="Company name" value={company.name} onChange={v => update('name', v)} required />
          <Field label="Company email" type="email" value={company.email} onChange={v => update('email', v)} required />
          <Field label="Password" type="password" minLength="8" value={company.password} onChange={v => update('password', v)} required />
          <Field label="Website" type="url" value={company.website} onChange={v => update('website', v)} placeholder="https://example.com" required />
          <Field label="HR contact" value={company.poc} onChange={v => update('poc', v)} required />
        </>}
      </div>
      <button className="btn btn-primary btn-lg w-100 rounded-pill mt-4" disabled={loading}>{loading ? 'Creating account…' : 'Create account'}</button>
    </form>
    <div className="auth-note">Already registered? <button className="inline-button" onClick={onLogin}>Sign in</button></div>
  </div></section>
}

