import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { EmptyList, ErrorState, LoadingState, SectionTitle } from '../../components/ui/PortalUI'
import { useAuth } from '../auth/AuthContext'
import { getNotifications, markAllNotificationsRead, markNotificationRead } from '../../services/notificationService'
import { errorText } from '../../shared/api'

export default function NotificationsPage() {
  const { token } = useAuth()
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [working, setWorking] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getNotifications(token)
      setItems(data.items || [])
      setUnreadCount(data.unread_count || 0)
    } catch (requestError) { setError(errorText(requestError)) }
    finally { setLoading(false) }
  }, [token])

  useEffect(() => { load() }, [load])

  async function openNotification(item) {
    if (!item.read_at) {
      try {
        await markNotificationRead(token, item.id)
        setItems(current => current.map(entry => entry.id === item.id ? { ...entry, read_at: new Date().toISOString() } : entry))
        setUnreadCount(count => Math.max(0, count - 1))
      } catch (requestError) { setError(errorText(requestError)); return }
    }
    if (item.link?.startsWith('/') && !item.link.startsWith('//')) navigate(item.link)
  }

  async function markAllRead() {
    setWorking(true)
    setError('')
    try {
      await markAllNotificationsRead(token)
      const timestamp = new Date().toISOString()
      setItems(current => current.map(item => item.read_at ? item : { ...item, read_at: timestamp }))
      setUnreadCount(0)
    } catch (requestError) { setError(errorText(requestError)) }
    finally { setWorking(false) }
  }

  if (loading) return <LoadingState label="Loading notifications" />
  if (error && !items.length) return <ErrorState message={error} onRetry={load} />
  return <section>
    <SectionTitle eyebrow="PORTAL UPDATES" title="Notifications" detail={`${unreadCount} unread notification${unreadCount === 1 ? '' : 's'}. Updates are created from placement portal activity.`} action={<button className="btn btn-outline-primary rounded-pill" onClick={markAllRead} disabled={!unreadCount || working}>{working ? 'Updating…' : 'Mark all as read'}</button>} />
    {error && <div className="alert alert-danger" role="alert">{error}</div>}
    <div className="panel notification-list">
      {items.map(item => <article className={`notification-row ${item.read_at ? '' : 'notification-unread'}`} key={item.id}>
        <span className="notification-indicator" aria-hidden="true" />
        <div className="notification-content"><small className="auth-kicker">{item.category}</small><h2 className="h6 mb-1">{item.title}</h2><p className="mb-1 text-secondary">{item.message}</p><time className="small text-secondary" dateTime={item.created_at}>{dateTimeLabel(item.created_at)}</time></div>
        {item.link && <button className="btn btn-sm btn-outline-secondary rounded-pill" onClick={() => openNotification(item)}>Open</button>}
      </article>)}
      {!items.length && <EmptyList title="No notifications yet" detail="Portal updates will appear here when there is activity for your account." />}
    </div>
    <p className="small text-secondary mt-3">Need a different page? <Link to="/dashboard">Return to your dashboard</Link>.</p>
  </section>
}

function dateTimeLabel(value) {
  const date = value ? new Date(value) : null
  return date && !Number.isNaN(date.valueOf()) ? new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date) : 'Recently'
}
