import { Link } from 'react-router-dom'
import { MiniStat } from '../../components/ui/PortalUI'

export default function LandingPage() {
  return <section className="hero row align-items-center g-5">
    <div className="col-lg-7">
      <div className="eyebrow"><span className="eyebrow-line" /> INSTITUTE PLACEMENT MANAGEMENT</div>
      <h1>Make every placement<br /><span className="text-gradient">journey count.</span></h1>
      <p className="hero-copy">One place for students to discover opportunities, companies to meet talent, and placement teams to keep everything moving.</p>
      <div className="d-flex flex-wrap gap-3 mt-4">
        <Link className="btn btn-primary btn-lg rounded-pill px-4" to="/register">Get started <span aria-hidden="true">→</span></Link>
        <Link className="btn btn-outline-secondary btn-lg rounded-pill px-4" to="/login">Sign in</Link>
      </div>
      <div className="hero-proof"><span>Admin approval</span><span>Eligibility checks</span><span>Live application tracking</span></div>
    </div>
    <div className="col-lg-5">
      <div className="hero-card">
        <div className="hero-card-top"><span className="hero-icon">✦</span><span className="badge rounded-pill text-bg-success-subtle">PLACEMENT SEASON</span></div>
        <h2>Your next opportunity<br />starts here.</h2>
        <div className="mini-stat-row"><MiniStat value="01" label="Explore drives" /><MiniStat value="02" label="Apply with confidence" /><MiniStat value="03" label="Track your outcome" /></div>
        <div className="hero-card-foot"><span className="pulse-dot" /> A clearer path from campus to career</div>
      </div>
    </div>
  </section>
}

