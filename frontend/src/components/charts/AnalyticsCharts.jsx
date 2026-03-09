import { Bar, Doughnut, Line } from 'react-chartjs-2'
import { ArcElement, BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale, LineElement, PointElement, Tooltip } from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Tooltip, Legend)

const colors = ['#315bea', '#8064db', '#e5a340', '#21a67b', '#d76c68', '#3989b8']
export const lineChartOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
export const barChartOptions = { ...lineChartOptions, indexAxis: 'y' }

export function AnalyticsChartCard({ title, children, empty = false }) {
  return <div className="panel analytics-chart"><h2>{title}</h2><div className="chart-area">{empty ? <div className="chart-empty">No activity in this date range.</div> : children}</div></div>
}

export function ChartDataTable({ caption, headers, rows }) {
  return <table className="visually-hidden"><caption>{caption}</caption><thead><tr>{headers.map(header => <th scope="col" key={header}>{header}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={`${index}-${row[0]}`}>{row.map((cell, cellIndex) => <td key={`${index}-${cellIndex}`}>{cell ?? '—'}</td>)}</tr>)}</tbody></table>
}

export function TrendChart({ rows }) {
  return <><Line role="img" aria-label="Line chart showing applications and placements over time" data={{ labels: rows.map(row => row.month), datasets: [
    { label: 'Applications', data: rows.map(row => row.applications), borderColor: colors[0], backgroundColor: colors[0], tension: .3 },
    { label: 'Selections', data: rows.map(row => row.placements), borderColor: colors[3], backgroundColor: colors[3], tension: .3 },
  ] }} options={lineChartOptions} /><ChartDataTable caption="Applications and selections by month" headers={['Month', 'Applications', 'Selections']} rows={rows.map(row => [row.month, row.applications, row.placements])} /></>
}

export function StatusChart({ distribution }) {
  const labels = Object.keys(distribution || {})
  const values = Object.values(distribution || {})
  if (!labels.length || !values.some(Boolean)) return <AnalyticsChartCard title="Application status" empty />
  return <><Doughnut role="img" aria-label="Doughnut chart showing application status distribution" data={{ labels: labels.map(label => label.replaceAll('_', ' ')), datasets: [{ data: values, backgroundColor: labels.map((_, index) => colors[index % colors.length]) }] }} options={{ responsive: true, plugins: { legend: { position: 'bottom' } } }} /><ChartDataTable caption="Applications by status" headers={['Status', 'Applications']} rows={labels.map((label, index) => [label.replaceAll('_', ' '), values[index]])} /></>
}

export function RankingChart({ labels, values, label, horizontal = true }) {
  return <><Bar role="img" aria-label={`Bar chart showing ${label.toLowerCase()}`} data={{ labels, datasets: [{ label, data: values, backgroundColor: colors[1], borderRadius: 7 }] }} options={horizontal ? barChartOptions : lineChartOptions} /><ChartDataTable caption={`${label} by category`} headers={['Category', label]} rows={labels.map((item, index) => [item, values[index]])} /></>
}
