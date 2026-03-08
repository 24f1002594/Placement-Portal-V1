import { useEffect, useState } from 'react'
import { errorText } from '../../shared/api'
import { uploadStudentResume } from '../../services/studentService'

export default function StudentResumePanel({ token, filename, setNotice, onUploaded }) {
  const [uploading, setUploading] = useState(false)
  const [currentFilename, setCurrentFilename] = useState(filename || '')
  useEffect(() => setCurrentFilename(filename || ''), [filename])
  async function upload(file) {
    if (!file) return
    setUploading(true)
    try {
      const result = await uploadStudentResume(token, file)
      setCurrentFilename(result.resume_filename)
      await onUploaded?.()
      setNotice(`Resume uploaded: ${result.resume_filename}`)
    } catch (error) { setNotice(errorText(error)) }
    finally { setUploading(false) }
  }
  return <label className="resume-upload"><span><strong>{currentFilename ? 'Replace resume' : 'Upload resume'}</strong><small>{uploading ? 'Uploading…' : 'PDF or Word document, max 6 MB'}</small></span><input type="file" accept=".pdf,.doc,.docx" disabled={uploading} onChange={event => upload(event.target.files?.[0])} /></label>
}
