import { useEffect, useState } from 'react'
import { errorText } from '../../shared/api'
import { downloadApplicationExport, getApplicationExportStatus, requestApplicationExport } from '../../services/studentService'
import { saveBlob } from '../../utils/format'
import { SectionTitle } from '../../components/ui/PortalUI'

export default function StudentReportsPanel({ token, setNotice, standalone = false }) {
  const [jobId, setJobId] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(false)
  useEffect(() => {
    if (!jobId || !['queued', 'running'].includes(status)) return undefined
    const timer = window.setInterval(async () => {
      try {
        const current = await getApplicationExportStatus(token, jobId)
        setStatus(current.status)
        if (current.status === 'completed') setNotice('Your CSV export is ready to download.')
        if (current.status === 'failed') setNotice(current.error || 'The CSV export could not be created.')
      } catch (error) { setNotice(errorText(error)) }
    }, 2000)
    return () => window.clearInterval(timer)
  }, [jobId, status, token, setNotice])

  async function start() {
    setLoading(true)
    try { const job = await requestApplicationExport(token); setJobId(job.job_id); setStatus(job.status); setNotice('Export queued. You can keep using the portal while it runs.') }
    catch (error) { setNotice(errorText(error)) }
    finally { setLoading(false) }
  }
  async function download() {
    try { saveBlob(await downloadApplicationExport(token, jobId), 'placement-applications.csv') }
    catch (error) { setNotice(errorText(error)) }
  }

  return <section>
    {standalone && <SectionTitle eyebrow="STUDENT REPORTS" title="Application reports" detail="Generate and download a private CSV of your placement applications." />}
    <div className="panel"><div className="panel-heading"><div><div className="auth-kicker">APPLICATION HISTORY</div><h2>Export your application report</h2></div><button className="btn btn-primary rounded-pill" onClick={start} disabled={loading}>{loading ? 'Queueing…' : 'Create CSV export'}</button></div>
      {jobId && <div className="export-banner"><span>Export status: <strong>{status || 'queued'}</strong></span><div className="d-flex gap-2"><button className="btn btn-sm btn-outline-primary" onClick={async () => { try { const current = await getApplicationExportStatus(token, jobId); setStatus(current.status) } catch (error) { setNotice(errorText(error)) } }}>Check status</button><button className="btn btn-sm btn-primary" disabled={status !== 'completed'} onClick={download}>Download CSV</button></div></div>}
      {!jobId && <p className="text-secondary mb-0">The export runs in the background and only your authenticated account can download it.</p>}
    </div>
  </section>
}
