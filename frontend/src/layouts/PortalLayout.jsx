import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'
import useNetworkStatus from '../hooks/useNetworkStatus'
import useServiceWorkerUpdate from '../hooks/useServiceWorkerUpdate'
import useTheme from '../hooks/useTheme'

export default function PortalLayout({ children }) {
  const { user, notice, setNotice, logout } = useAuth()
  const online = useNetworkStatus()
  const { updateReady, activateUpdate } = useServiceWorkerUpdate()
  const { theme, toggleTheme } = useTheme()
  return <>
    <header className="topbar">
      <div className="container-fluid shell d-flex align-items-center justify-content-between">
        <Link className="brand-button text-decoration-none" to={user ? '/dashboard' : '/'}>
          <span className="brand-mark">P</span><span>Placement<span className="brand-light">Portal</span></span>
        </Link>
        <div className="d-flex align-items-center gap-3">
          <nav className="portal-links" aria-label="Main navigation">{!user && <NavLink to="/analytics">Analytics</NavLink>}{user && <><NavLink to="/notifications">Notifications</NavLink><NavLink to="/settings">Settings</NavLink></>}<NavLink to="/ats">ATS screener</NavLink></nav>
          <button className="btn btn-sm btn-outline-secondary rounded-pill px-2 theme-toggle" type="button" onClick={toggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}><svg aria-hidden="true" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{theme === 'dark' ? <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" /></> : <path d="M20.5 14.2A8.4 8.4 0 0 1 9.8 3.5 8.5 8.5 0 1 0 20.5 14.2Z" />}</svg></button>
          {user ? <>
            <span className="user-chip d-none d-sm-inline-flex"><span className="status-dot" />{user.name || user.email} · {user.role}</span>
            <button className="btn btn-sm btn-outline-secondary rounded-pill px-3" onClick={logout}>Sign out</button>
          </> : <>
            <Link className="btn btn-sm topbar-signin" to="/login" onClick={() => setNotice('')}>Sign in</Link>
            <Link className="btn btn-sm btn-primary rounded-pill px-3" to="/register" onClick={() => setNotice('')}>Create account</Link>
          </>}
        </div>
      </div>
    </header>
    {user?.role === 'student' && <nav className="role-nav shell" aria-label="Student navigation"><NavLink to="/student" end>Overview</NavLink><NavLink to="/student/jobs">Job listings</NavLink><NavLink to="/student/saved">Saved</NavLink><NavLink to="/student/applications">Applications</NavLink><NavLink to="/student/profile">Profile</NavLink><NavLink to="/student/resume">Resume</NavLink><NavLink to="/student/reports">Reports</NavLink><NavLink to="/analytics/student">Analytics</NavLink></nav>}
    {user?.role === 'company' && <nav className="role-nav shell" aria-label="Company navigation"><NavLink to="/company" end>Overview</NavLink><NavLink to="/company/drives">Placement drives</NavLink><NavLink to="/company/profile">Company profile</NavLink><NavLink to="/analytics/company">Recruitment analytics</NavLink></nav>}
    {user?.role === 'admin' && <nav className="role-nav shell" aria-label="Administrator navigation"><NavLink to="/admin" end>Overview</NavLink><NavLink to="/admin/companies">Companies</NavLink><NavLink to="/admin/students">Students</NavLink><NavLink to="/admin/drives">Drives</NavLink><NavLink to="/admin/applications">Applications</NavLink><NavLink to="/analytics/admin">Analytics</NavLink></nav>}
    <main className="container-fluid shell page-shell">
      {!online && <div className="alert alert-warning" role="status">You are offline. The app shell is available, but portal data and submissions need a connection.</div>}
      {notice && <div className="alert alert-info alert-dismissible fade show" role="status">
        {notice}<button type="button" className="btn-close" onClick={() => setNotice('')} aria-label="Dismiss" />
      </div>}
      {updateReady && <div className="alert alert-primary d-flex justify-content-between align-items-center gap-3" role="status"><span>A portal update is ready.</span><button className="btn btn-sm btn-primary" onClick={activateUpdate}>Reload to update</button></div>}
      {children}
    </main>
    <footer className="footer shell">Placement Portal <span>·</span> Campus hiring, clearly managed</footer>
    {user && <nav className="mobile-bottom-nav" aria-label="Quick navigation">
      {user.role === 'student' && <><NavLink to="/student/jobs">Jobs</NavLink><NavLink to="/student/saved">Saved</NavLink><NavLink to="/student/applications">Applications</NavLink><NavLink to="/analytics/student">Insights</NavLink></>}
      {user.role === 'company' && <><NavLink to="/company" end>Overview</NavLink><NavLink to="/company/drives">Drives</NavLink><NavLink to="/company/profile">Profile</NavLink><NavLink to="/analytics/company">Insights</NavLink></>}
      {user.role === 'admin' && <><NavLink to="/admin/companies">Companies</NavLink><NavLink to="/admin/drives">Drives</NavLink><NavLink to="/admin/applications">Applications</NavLink><NavLink to="/analytics/admin">Insights</NavLink></>}
    </nav>}
  </>
}
