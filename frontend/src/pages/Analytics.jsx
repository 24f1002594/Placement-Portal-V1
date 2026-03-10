import { useEffect, useState } from 'react'
import { Bar, Doughnut, Line } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Tooltip, Legend } from 'chart.js'
import { getPublicPlacementStats } from '../services/analyticsService'
import { ChartDataTable } from '../components/charts/AnalyticsCharts'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Tooltip, Legend)

export default function Analytics() {
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let active = true
    getPublicPlacementStats().then(data => { if (active) setStats(data) })
      .catch(() => { if (active) setError('Placement statistics are unavailable right now. Please try again later.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  if (loading) return <div className="panel analytics-message" role="status">Loading placement analytics…</div>
  if (error) return <div className="panel analytics-message"><h1 className="h4">Analytics could not load</h1><p className="text-secondary">{error}</p><button className="btn btn-outline-primary rounded-pill" onClick={() => window.location.reload()}>Try again</button></div>
  const trend = stats.monthly_trend || []
  const statusLabels = Object.keys(stats.status_distribution || {})
  const statusValues = Object.values(stats.status_distribution || {})
  const hasData = stats.total_students || stats.total_companies || stats.total_drives || stats.total_placements

  return <section>
    <div className="section-title"><div className="auth-kicker">PUBLIC PLACEMENT INSIGHTS</div><h1>Placement analytics</h1><p>Aggregated activity from the placement portal. No student or account details are shown.</p></div>
    {!hasData && <div className="alert alert-light border">There is not enough placement activity to show meaningful statistics yet.</div>}
    <div className="row g-3 mb-4">{[
      ['Total students', stats.total_students], ['Approved companies', stats.total_companies], ['Placement drives', stats.total_drives], ['Selected students', stats.total_placements], ['Average CTC', `${Number(stats.avg_ctc || 0).toFixed(2)} LPA`],
    ].map(([label, value], i) => <div className="col-6 col-xl" key={label}><div className={`stat-card analytics-stat ${i % 2 ? 'stat-green' : ''}`}><div><small>{label}</small><strong>{value}</strong></div></div></div>)}</div>
    <div className="row g-4">
      <div className="col-xl-8"><ChartPanel title="Applications and placements by month">{trend.length ? <><Line role="img" aria-label="Line chart showing applications and placements by month" data={{ labels: trend.map(row => row.month), datasets: [{ label: 'Applications', data: trend.map(row => row.applications), borderColor: '#315bea', backgroundColor: '#315bea', tension: .3 }, { label: 'Selected', data: trend.map(row => row.placements), borderColor: '#21a67b', backgroundColor: '#21a67b', tension: .3 }] }} options={chartOptions} /><ChartDataTable caption="Applications and selections by month" headers={['Month', 'Applications', 'Selections']} rows={trend.map(row => [row.month, row.applications, row.placements])} /></> : <EmptyChart />}</ChartPanel></div>
      <div className="col-xl-4"><ChartPanel title="Application status">{statusLabels.length && statusValues.some(Boolean) ? <><Doughnut role="img" aria-label="Doughnut chart showing the application status distribution" data={{ labels: statusLabels.map(label => label.replace('_', ' ')), datasets: [{ data: statusValues, backgroundColor: ['#315bea', '#8064db', '#e5a340', '#21a67b', '#d76c68'] }] }} options={{ responsive: true, plugins: { legend: { position: 'bottom' } } }} /><ChartDataTable caption="Applications by status" headers={['Status', 'Applications']} rows={statusLabels.map((label, index) => [label.replaceAll('_', ' '), statusValues[index]])} /></> : <EmptyChart />}</ChartPanel></div>
      <div className="col-xl-6"><ChartPanel title="Top companies by approved drives">{stats.top_companies?.length ? <><Bar role="img" aria-label="Bar chart showing companies with the most approved drives" data={{ labels: stats.top_companies.map(company => company.name), datasets: [{ label: 'Drives', data: stats.top_companies.map(company => company.drives), backgroundColor: '#5577e8', borderRadius: 7 }] }} options={{ ...chartOptions, indexAxis: 'y' }} /><ChartDataTable caption="Approved drives by company" headers={['Company', 'Drives']} rows={stats.top_companies.map(company => [company.name, company.drives])} /></> : <EmptyChart />}</ChartPanel></div>
      <div className="col-xl-6"><ChartPanel title="In-demand skills">{stats.top_skills?.length ? <><Bar role="img" aria-label="Bar chart showing the most requested skills" data={{ labels: stats.top_skills.map(skill => skill.skill), datasets: [{ label: 'Drives mentioning skill', data: stats.top_skills.map(skill => skill.count), backgroundColor: '#35ad88', borderRadius: 7 }] }} options={chartOptions} /><ChartDataTable caption="Drives mentioning each in-demand skill" headers={['Skill', 'Drives']} rows={stats.top_skills.map(skill => [skill.skill, skill.count])} /></> : <EmptyChart />}</ChartPanel></div>
    </div>
  </section>
}

const chartOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
function ChartPanel({ title, children }) { return <div className="panel analytics-chart"><h2>{title}</h2><div className="chart-area">{children}</div></div> }
function EmptyChart() { return <div className="chart-empty">No activity to chart yet.</div> }
