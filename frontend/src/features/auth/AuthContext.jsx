import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { errorText } from '../../shared/api'
import { fetchCurrentUser, registerAccount, signIn } from '../../services/authService'

const AuthContext = createContext(null)
const TOKEN_KEY = 'token'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || '')
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem(TOKEN_KEY)))
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')

  const refreshUser = useCallback(async (candidateToken = token) => {
    if (!candidateToken) return null
    try {
      const profile = await fetchCurrentUser(candidateToken)
      setUser(profile)
      return profile
    } catch (error) {
      setUser(null)
      if ([401, 422].includes(error?.response?.status)) {
        localStorage.removeItem(TOKEN_KEY)
        setToken('')
        setNotice('Your session has expired. Please sign in again.')
      } else {
        setNotice('The portal is offline. Your saved sign-in will be restored when the connection returns.')
      }
      return null
    }
  }, [token])

  useEffect(() => {
    if (!token) { setLoading(false); return }
    refreshUser(token).finally(() => setLoading(false))
  // Restore exactly once after a page load; refreshUser is also used by profile updates.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const restoreWhenOnline = () => {
      if (token && !user) refreshUser(token).finally(() => setLoading(false))
    }
    window.addEventListener('online', restoreWhenOnline)
    return () => window.removeEventListener('online', restoreWhenOnline)
  }, [token, user, refreshUser])

  const login = useCallback(async credentials => {
    setBusy(true)
    setNotice('')
    try {
      const accessToken = await signIn(credentials)
      localStorage.setItem(TOKEN_KEY, accessToken)
      setToken(accessToken)
      const profile = await refreshUser(accessToken)
      if (!profile) throw new Error('Could not load your account. Check your connection and try again.')
      return profile
    } catch (error) {
      setNotice(error?.response ? errorText(error) : error.message || 'Sign in failed. Please try again.')
      return null
    } finally { setBusy(false) }
  }, [refreshUser])

  const register = useCallback(async (role, values) => {
    setBusy(true)
    setNotice('')
    try {
      await registerAccount(role, values)
      setNotice('Registration received. You can now sign in.')
      return true
    } catch (error) {
      setNotice(errorText(error))
      return false
    } finally { setBusy(false) }
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY)
    setToken('')
    setUser(null)
    setNotice('You have been signed out.')
  }, [])

  const value = useMemo(() => ({ token, user, loading, busy, notice, setNotice, login, register, logout, refreshUser }),
    [token, user, loading, busy, notice, login, register, logout, refreshUser])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used within AuthProvider')
  return value
}
