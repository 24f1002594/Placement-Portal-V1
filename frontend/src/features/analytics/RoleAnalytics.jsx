import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { errorText } from '../../shared/api'
import { getRoleAnalytics } from '../../services/analyticsService'
import { AnalyticsChartCard, RankingChart, StatusChart, TrendChart } from '../../components/charts/AnalyticsCharts'
import { SectionTitle, StatCard } from '../../components/ui/PortalUI'

const EMPTY_RANGE = { start: '', end: '' }

export default function RoleAnalytics() {
  const { token, user } = useAuth()
  const [range, setRange] = useState(EMPTY_RANGE)
  const [appliedRange, setAppliedRange] = useState(EMPTY_RANGE)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try { setData(await getRoleAnalytics(token, user.role, appliedRange)) }
    catch (requestError) { setError(errorText(requestError)) }
    finally { setLoading(false) }
  }, [token, user.role, appliedRange])
  useEffect(() => { load() }, [load])

  const roleLabel = user.role === 'company' ? 'Recruiter' : user.role === 'admin' ? 'Placement office' : 'Student'
  const cards = !data ? [] : user.role === 'student' ? [
    ['Applications', data.total_applications], ['Under review', data.under_review], ['Shortlisted', data.shortlisted], ['Interview invitations', data.interview_invitations], ['Selected', data.selected],
  ] : user.role === 'company' ? [
    ['Active openings', data.active_job_openings], ['Applicants', data.total_applicants], ['Shortlisted', data.shortlisted_candidates], ['Interviews', data.interview_invitations], ['Interview conversion', `${data.interview_conversion_rate}%`],
  ] : [
    ['Students', data.total_students], ['Eligible students', data.eligible_students], ['Placed students', data.placed_students], ['Placement rate', `${data.placement_percentage}%`], ['Average CTC', `${Number(data.salary.average_ctc).toFixed(2)} LPA`],
  ]

  return <section>
    <SectionTitle eyebrow={`${roleLabel.toUpperCase()} ANALYTICS`} title={`${roleLabel} analytics`} detail="Metrics are calculated from current portal records. Adjust the date range to focus the activity charts." />
    <div className="panel analytics-filters mb-4"><label>From<input className="form-control" type="date" value={range.start} max={range.end || undefined} onChange={event => setRange(current => ({ ...current, start: event.target.value }))} /></label><label>To<input className="form-control" type="date" value={range.end} min={range.start || undefined} onChange={event => setRange(current => ({ ...current, end: event.target.value }))} /></label><button className="btn btn-outline-secondary rounded-pill" onClick={() => { setRange(EMPTY_RANGE); setAppliedRange(EMPTY_RANGE) }}>Last 180 days</button><button className="btn btn-primary rounded-pill" onClick={() => setAppliedRange({ ...range })} disabled={loading}>Apply dates</button></div>
    {error && <div className="alert alert-danger" role="alert"><span>{error}</span> <button className="btn btn-sm btn-outline-danger ms-2" onClick={load}>Retry</button></div>}
    {loading ? <div className="panel analytics-message" role="status">Loading analytics…</div> : data && <>
      <div className="row g-3 mb-4">{cards.map(([label, value], index) => <div className="col-6 col-xl" key={label}><StatCard label={label} value={value} icon={['▤', '◷', '✓', '↗', '★'][index]} tone={index % 2 ? 'green' : 'blue'} /></div>)}</div>
      <div className="row g-4">
        <div className="col-xl-8"><AnalyticsChartCard title="Applications and placements over time" empty={!data.monthly_trend?.some(row => row.applications || row.placements)}><TrendChart rows={data.monthly_trend || []} /></AnalyticsChartCard></div>
        {data.status_distribution && <div className="col-xl-4"><AnalyticsChartCard title="Application status" empty={!Object.values(data.status_distribution).some(Boolean)}><StatusChart distribution={data.status_distribution} /></AnalyticsChartCard></div>}
        {user.role === 'admin' && <>
          <div className="col-xl-6"><AnalyticsChartCard title="Students by department" empty={!data.department_placements?.some(row => row.placed)}><RankingChart labels={(data.department_placements || []).map(row => row.department)} values={(data.department_placements || []).map(row => row.placed)} label="Placed students" /></AnalyticsChartCard></div>
          <div className="col-xl-6"><AnalyticsChartCard title="Company hiring" empty={!data.company_hiring?.some(row => row.selected)}><RankingChart labels={(data.company_hiring || []).map(row => row.company)} values={(data.company_hiring || []).map(row => row.selected)} label="Selected students" /></AnalyticsChartCard></div>
          <div className="col-xl-6"><AnalyticsChartCard title="Yearly placements" empty={!data.yearly_placements.length}><RankingChart labels={data.yearly_placements.map(row => row.year)} values={data.yearly_placements.map(row => row.placements)} label="Placements" horizontal={false} /></AnalyticsChartCard></div>
          <div className="col-xl-6"><div className="panel"><h2>Placement and salary details</h2><p className="text-secondary mb-2">Eligible students placed: <strong>{data.eligible_placed_students}</strong> / {data.eligible_students} ({data.eligible_placement_percentage}%)</p><p className="text-secondary mb-0">Highest {Number(data.salary.highest_ctc).toFixed(2)} LPA · Median {Number(data.salary.median_ctc).toFixed(2)} LPA</p></div></div>
        </>}
      </div>
    </>}
  </section>
}
