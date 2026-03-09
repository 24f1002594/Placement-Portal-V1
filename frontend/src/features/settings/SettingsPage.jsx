import { SectionTitle } from '../../components/ui/PortalUI'
import { useAuth } from '../auth/AuthContext'
import useTheme from '../../hooks/useTheme'

export default function SettingsPage() {
  const { user } = useAuth()
  const { theme, setTheme } = useTheme()
  return <section>
    <SectionTitle eyebrow="ACCOUNT PREFERENCES" title="Settings" detail="Manage the preferences available for your portal account." />
    <div className="panel settings-panel">
      <h2 className="h5">Appearance</h2>
      <p className="text-secondary">Choose a theme for this browser. Your choice is saved locally on this device.</p>
      <div className="d-flex gap-3 flex-wrap" role="group" aria-label="Choose appearance theme">
        {['light', 'dark'].map(option => <button type="button" key={option} className={`btn ${theme === option ? 'btn-primary' : 'btn-outline-secondary'} rounded-pill text-capitalize`} aria-pressed={theme === option} onClick={() => setTheme(option)}>{option}</button>)}
      </div>
    </div>
    <div className="panel settings-panel mt-3">
      <h2 className="h5">Signed-in account</h2>
      <dl className="row mb-0"><dt className="col-sm-3">Name</dt><dd className="col-sm-9">{user?.name || '—'}</dd><dt className="col-sm-3">Email</dt><dd className="col-sm-9">{user?.email || '—'}</dd><dt className="col-sm-3">Account type</dt><dd className="col-sm-9 text-capitalize">{user?.role || '—'}</dd></dl>
    </div>
    <p className="small text-secondary mt-3">Portal preferences do not change your account credentials or placement records.</p>
  </section>
}
