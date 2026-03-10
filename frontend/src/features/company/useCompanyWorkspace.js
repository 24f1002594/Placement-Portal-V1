import { useCallback, useEffect, useState } from 'react'
import * as companyService from '../../services/companyService'
import { errorText } from '../../shared/api'
import { saveBlob } from '../../utils/format'

export const blankDrive = { title: '', desc: '', pref: '', min_cgpa: 6, drive_date: '', deadline: '', ctc: '', eligible_branches: 'All', eligible_years: 'All' }

export default function useCompanyWorkspace({ token, user, refreshUser, setNotice }) {
  const [drives, setDrives] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDrives = useCallback(async () => {
    setLoading(true)
    setError('')
    try { setDrives(await companyService.getCompanyDrives(token)) }
    catch (requestError) { setError(errorText(requestError)); throw requestError }
    finally { setLoading(false) }
  }, [token])

  useEffect(() => {
    if (user?.status === 'approved') loadDrives().catch(error => setNotice(errorText(error)))
    else setLoading(false)
  }, [loadDrives, user?.status, setNotice])

  const createDrive = useCallback(async values => {
    try {
      await companyService.createCompanyDrive(token, { ...values, deadline: new Date(`${values.deadline}T23:59:00`).toISOString() })
      await loadDrives()
      setNotice('Drive submitted for institute approval.')
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [loadDrives, setNotice, token])

  const editDrive = useCallback(async (driveId, values) => {
    try {
      await companyService.editCompanyDrive(token, driveId, { ...values, deadline: new Date(`${values.deadline}T23:59:00`).toISOString(), drive_date: new Date(`${values.drive_date}T12:00:00`).toISOString() })
      await loadDrives()
      setNotice('Drive updated and returned to placement office review.')
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [loadDrives, setNotice, token])

  const closeDrive = useCallback(async driveId => {
    try {
      await companyService.closeCompanyDrive(token, driveId)
      await loadDrives()
      setNotice('Placement drive closed.')
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [loadDrives, setNotice, token])

  const updateProfile = useCallback(async values => {
    try {
      await companyService.updateCompanyProfile(token, values)
      await refreshUser()
      setNotice('Company profile updated.')
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [refreshUser, setNotice, token])

  const loadApplicants = useCallback(async driveId => {
    try { return await companyService.getDriveApplicants(token, driveId) }
    catch (error) { setNotice(errorText(error)); throw error }
  }, [setNotice, token])

  const updateApplicant = useCallback(async (driveId, studentId, status, interviewTime) => {
    try {
      await companyService.updateApplicant(token, { did: driveId, sid: studentId, status, time: interviewTime })
      setNotice(`Application updated to ${status}.`)
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [setNotice, token])

  const downloadResume = useCallback(async (driveId, studentId) => {
    try {
      const blob = await companyService.downloadApplicantResume(token, driveId, studentId)
      saveBlob(blob, `${studentId}-resume`)
    } catch (error) { setNotice(errorText(error)) }
  }, [setNotice, token])

  const downloadApplicants = useCallback(async driveId => {
    try {
      const blob = await companyService.downloadApplicantsCsv(token, driveId)
      saveBlob(blob, 'placement-applicants.csv')
    } catch (error) { setNotice(errorText(error)) }
  }, [setNotice, token])

  const bulkUpdateApplicants = useCallback(async (driveId, studentIds, status) => {
    try {
      await companyService.bulkUpdateApplicants(token, driveId, studentIds, status)
      setNotice(`${studentIds.length} applicants ${status === 'shortlisted' ? 'shortlisted' : 'rejected'}.`)
      return true
    } catch (error) { setNotice(errorText(error)); return false }
  }, [setNotice, token])

  return { drives, loading, error, loadDrives, createDrive, editDrive, closeDrive, updateProfile, loadApplicants, updateApplicant, downloadResume, downloadApplicants, bulkUpdateApplicants }
}
