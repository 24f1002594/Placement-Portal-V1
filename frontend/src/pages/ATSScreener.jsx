import { useState } from 'react'
import { Link } from 'react-router-dom'
import { analyzeResumeFile, scoreResumeText } from '../services/atsService'

export default function ATSScreener() {
  const [resume, setResume] = useState('')
  const [resumeFile, setResumeFile] = useState(null)
  const [jobDescription, setJobDescription] = useState('')
  const [preferences, setPreferences] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function scoreResume(event) {
    event.preventDefault()
    setError('')
    setResult(null)
    if ((!resume.trim() && !resumeFile) || !jobDescription.trim()) {
      setError('Provide resume text or upload a PDF/DOCX resume, and enter the job description.')
      return
    }
    if (resumeFile && resumeFile.size > 6 * 1024 * 1024) {
      setError('Resume files must be 6 MB or smaller.')
      return
    }
    setLoading(true)
    try {
      const data = resumeFile
        ? await analyzeResumeFile(resumeFile, jobDescription.trim(), preferences.trim())
        : await scoreResumeText({ resume: resume.trim(), job_description: jobDescription.trim(), preferences: preferences.trim() })
      setResult(data)
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The resume could not be scored. Please try again.')
    } finally { setLoading(false) }
  }

  return <section>
    <div className="section-title"><div className="auth-kicker">CAREER TOOLS</div><h1>ATS resume screener</h1><p>Compare resume keywords with a job description. Your submitted text is only used for this score and is not saved.</p></div>
    <div className="row g-4 align-items-start">
      <div className="col-lg-6"><form className="panel d-grid gap-3" onSubmit={scoreResume}>
        <label className="form-label mb-0">Resume text<textarea className="form-control mt-2" rows="7" value={resume} onChange={e => setResume(e.target.value)} placeholder="Paste resume text here, or upload a PDF/DOCX below" /></label>
        <label className="form-label mb-0">Or upload a resume <span className="text-secondary fw-normal">(PDF or DOCX, up to 6 MB)</span><input className="form-control mt-2" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={event => { setResumeFile(event.target.files?.[0] || null); setError('') }} /></label>
        {resumeFile && <div className="small text-secondary">Selected: {resumeFile.name} <button className="inline-button" type="button" onClick={() => setResumeFile(null)}>Remove file</button></div>}
        <label className="form-label mb-0">Job description<textarea className="form-control mt-2" rows="7" value={jobDescription} onChange={e => setJobDescription(e.target.value)} placeholder="Paste the role description and requirements" /></label>
        <label className="form-label mb-0">Preferred skills or terms <span className="text-secondary fw-normal">(optional, comma-separated)</span><input className="form-control mt-2" value={preferences} onChange={e => setPreferences(e.target.value)} placeholder="Python, teamwork, cloud platforms" /></label>
        {error && <div className="alert alert-danger mb-0" role="alert">{error}</div>}
        <button className="btn btn-primary rounded-pill" disabled={loading}>{loading ? 'Scoring…' : 'Score resume'}</button>
      </form></div>
      <div className="col-lg-6">{result ? <div className="d-grid gap-3">
        <div className="panel text-center"><div className="auth-kicker">ATS COMPATIBILITY ESTIMATE</div><div className="ats-score">{result.score}%</div><p className="text-secondary mb-1">{result.matched.length} of {result.total_keywords} keywords matched</p>{result.score_method && <small className="text-secondary">{result.score_method}</small>}</div>
        {result.parsed && <div className="panel"><h2 className="h5">Resume sections detected</h2><p className="small text-secondary">Completeness: {result.parsed.completeness_score}% based on contact details, skills, education, and experience sections.</p><div className="row g-2 small"><div className="col-sm-6"><strong>Name:</strong> {result.parsed.name || 'Not detected'}</div><div className="col-sm-6"><strong>Email:</strong> {result.parsed.email || 'Not detected'}</div><div className="col-sm-6"><strong>Phone:</strong> {result.parsed.phone || 'Not detected'}</div><div className="col-sm-6"><strong>Skills:</strong> {result.parsed.skills.join(', ') || 'No known skills detected'}</div><div className="col-12"><strong>Education:</strong> {result.parsed.education.join(' · ') || 'Section not detected'}</div><div className="col-12"><strong>Experience:</strong> {result.parsed.experience.join(' · ') || 'Section not detected'}</div></div></div>}
        <div className="panel"><h2 className="h5">Matched keywords <span className="count-pill">{result.matched.length}</span></h2><KeywordList values={result.matched} empty="No keywords matched yet." /></div>
        <div className="panel"><h2 className="h5">Missing keywords <span className="count-pill">{result.missing.length}</span></h2><KeywordList values={result.missing} empty="All extracted keywords matched." /></div>
        {result.recommendations?.length > 0 && <div className="panel"><h2 className="h5">Improvement suggestions</h2><ul className="mb-0">{result.recommendations.map(item => <li className="mb-2" key={item}>{item}</li>)}</ul></div>}
        <p className="small text-secondary">This transparent keyword and section check is an aid for editing. It does not predict or guarantee recruitment decisions.</p>
      </div> : <div className="panel ats-placeholder"><div className="auth-kicker">RESULTS</div><h2 className="h4 mt-2">Your match summary will appear here</h2><p className="text-secondary mb-0">Enter both required fields to see the score, matched keywords, missing keywords, and keyword total.</p></div>}</div>
    </div>
    <p className="small text-secondary mt-4"><Link to="/">Return to the portal home</Link></p>
  </section>
}

function KeywordList({ values, empty }) {
  return values.length ? <div className="d-flex flex-wrap gap-2 mt-3">{values.map(word => <span className="ats-keyword" key={word}>{word}</span>)}</div> : <p className="small text-secondary mt-3 mb-0">{empty}</p>
}
