export function Field({ label, type = 'text', value, onChange, ...props }) {
  const id = props.id || `field-${label.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`
  return <div className="col-md-6"><label className="form-label" htmlFor={id}>{label}</label><input className="form-control" id={id} type={type} value={value ?? ''} onChange={e => onChange(e.target.value)} {...props} /></div>
}

export function SectionTitle({ eyebrow, title, detail, action }) {
  return <div className="section-title d-flex align-items-end justify-content-between flex-wrap gap-3"><div><div className="auth-kicker">{eyebrow}</div><h1>{title}</h1>{detail && <p>{detail}</p>}</div>{action}</div>
}

export function StatCard({ label, value, icon, tone = 'blue' }) {
  return <div className={`stat-card stat-${tone}`}><span className="stat-icon">{icon}</span><div><small>{label}</small><strong>{value ?? 0}</strong></div></div>
}

export function StatusPill({ status = 'pending' }) {
  const label = ({ unapproved: 'Pending approval', approved: 'Approved', closed: 'Closed', expired: 'Closed', rejected: 'Rejected', flagged: 'Inactive', applied: 'Applied', shortlisted: 'Shortlisted', scheduled: 'Interview scheduled', offered: 'Offer received', offer_accepted: 'Offer accepted', offer_declined: 'Offer declined', withdrawn: 'Withdrawn', selected: 'Selected', cascade_flagged: 'Deactivated' })[status] || status
  return <span className={`status-badge status-${status}`}>{label}</span>
}
export function EmptyList({ title, detail, action, actionLabel = 'Clear search' }) { return <div className="empty-list"><span aria-hidden="true">⌕</span><strong>{title}</strong><small>{detail}</small>{action && <button type="button" className="btn btn-sm btn-outline-primary rounded-pill" onClick={action}>{actionLabel}</button>}</div> }
export function MiniStat({ value, label }) { return <div className="mini-stat"><span>{value}</span><small>{label}</small></div> }
export function LoadingState({ label = 'Loading…' }) { return <div className="panel workspace-loading" role="status"><span className="loading-line loading-line-wide" /><span className="loading-line" /><span className="loading-line loading-line-short" /><span className="visually-hidden">{label}</span></div> }
export function ErrorState({ title = 'This page could not load', message, onRetry }) { return <div className="panel" role="alert"><h2 className="h5">{title}</h2><p className="text-secondary">{message || 'Please check your connection and try again.'}</p>{onRetry && <button className="btn btn-outline-primary rounded-pill" onClick={onRetry}>Try again</button>}</div> }
export function PaginationControl({ page = 1, pages = 0, total = 0, perPage, per_page, onPage }) {
  perPage = perPage || per_page || 25
  if (total <= perPage && pages <= 1) return null
  const first = total ? (page - 1) * perPage + 1 : 0
  const last = Math.min(page * perPage, total)
  return <nav className="d-flex align-items-center justify-content-between gap-3 flex-wrap mt-3" aria-label="List pagination"><small className="text-secondary">Showing {first}–{last} of {total}</small><div className="d-flex gap-2"><button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => onPage(page - 1)} disabled={page <= 1}>Previous</button><span className="small align-self-center" aria-live="polite">Page {pages ? page : 0} of {pages}</span><button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => onPage(page + 1)} disabled={!pages || page >= pages}>Next</button></div></nav>
}

