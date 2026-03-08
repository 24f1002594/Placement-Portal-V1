import { useCallback, useEffect, useState } from 'react'
import { errorText } from '../../shared/api'
import { getStudentWorkspace, removeSavedStudentDrive, saveStudentDrive } from '../../services/studentService'

export default function useStudentWorkspace(token, setNotice) {
  const [drives, setDrives] = useState([])
  const [applications, setApplications] = useState([])
  const [saved, setSaved] = useState([])
  const [loading, setLoading] = useState(true)
  const reload = useCallback(async () => {
    setLoading(true)
    try {
      const workspace = await getStudentWorkspace(token)
      setDrives(workspace.drives)
      setApplications(workspace.applications)
      setSaved(workspace.saved)
    } catch (error) { setNotice(errorText(error)); throw error }
    finally { setLoading(false) }
  }, [token, setNotice])
  useEffect(() => { reload().catch(() => {}) }, [reload])
  const toggleSaved = useCallback(async driveId => {
    const alreadySaved = saved.some(drive => drive.id === driveId)
    const previous = saved
    setSaved(alreadySaved ? saved.filter(drive => drive.id !== driveId) : [...saved, drives.find(drive => drive.id === driveId)].filter(Boolean))
    try {
      if (alreadySaved) await removeSavedStudentDrive(token, driveId)
      else await saveStudentDrive(token, driveId)
    } catch (error) {
      setSaved(previous)
      setNotice(errorText(error))
      return false
    }
    return true
  }, [drives, saved, setNotice, token])
  return { drives, applications, saved, loading, reload, toggleSaved }
}
