import { BrowserRouter } from 'react-router-dom'
import { AuthProvider } from './features/auth/AuthContext'
import PortalLayout from './layouts/PortalLayout'
import PortalRoutes from './app/PortalRoutes'
import { ThemeProvider } from './hooks/useTheme'
import RouteErrorBoundary from './components/ui/RouteErrorBoundary'

export default function App() {
  return <BrowserRouter><AuthProvider><ThemeProvider><PortalLayout><RouteErrorBoundary><PortalRoutes /></RouteErrorBoundary></PortalLayout></ThemeProvider></AuthProvider></BrowserRouter>
}
