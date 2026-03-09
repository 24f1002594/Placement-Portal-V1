import { Component } from 'react'

export default class RouteErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { failed: false }
  }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (this.state.failed) {
      return <main className="shell page-shell"><section className="panel" role="alert"><div className="auth-kicker">PAGE ERROR</div><h1 className="h3">This page could not load</h1><p className="text-secondary">Your session and saved work are still here. Reload the page to try again.</p><button className="btn btn-primary rounded-pill" onClick={() => window.location.reload()}>Reload page</button></section></main>
    }
    return this.props.children
  }
}
