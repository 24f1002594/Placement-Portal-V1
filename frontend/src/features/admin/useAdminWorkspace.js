import { useCallback, useEffect, useState } from 'react'
import { getAdminPage, getAdminWorkspace, runAdminAction } from '../../services/adminService'
import { errorText } from '../../shared/api'

const PAGE_SIZE = 25
const EMPTY_DATA = { companies: [], students: [], drives: [], applications: [] }

export default function useAdminWorkspace(token, setNotice, resource = 'all') {
  const [data, setData] = useState({ companies: [], students: [], drives: [], applications: [] })
  const [pagination, setPagination] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  useEffect(() => {
    const timer = window.setTimeout(() => { setPage(1); setQuery(search.trim()) }, 250)
    return () => window.clearTimeout(timer)
  }, [search])

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      if (resource === 'all') {
        const pages = await getAdminWorkspace(token)
        setData(Object.fromEntries(Object.entries(pages).map(([key, value]) => [key, value.items || []])))
        setPagination(Object.fromEntries(Object.entries(pages).map(([key, value]) => [key, value])))
      } else {
        const result = await getAdminPage(token, resource, { page, per_page: PAGE_SIZE, q: query })
        setData(current => ({ ...EMPTY_DATA, ...current, [resource]: result.items || [] }))
        setPagination(current => ({ ...current, [resource]: result }))
      }
    }
    catch (requestError) { setError(errorText(requestError)); throw requestError }
    finally { setLoading(false) }
  }, [page, query, resource, token])
  useEffect(() => { load().catch(error => setNotice(errorText(error))) }, [load, setNotice])
  const action = useCallback(async (path, payload = {}) => {
    try {
      await runAdminAction(token, path, payload)
      await load()
      setNotice('Admin action completed.')
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [load, setNotice, token])
  return { ...data, pagination, loading, error, load, action, page, setPage, search, setSearch }
}
