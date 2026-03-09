import { useEffect, useRef, useState } from 'react'

export default function useServiceWorkerUpdate() {
  const [waitingWorker, setWaitingWorker] = useState(null)
  const reloadAfterUpdate = useRef(false)
  useEffect(() => {
    if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return undefined
    const onControllerChange = () => { if (reloadAfterUpdate.current) window.location.reload() }
    navigator.serviceWorker.addEventListener('controllerchange', onControllerChange)
    navigator.serviceWorker.register('/sw.js').then(registration => {
      if (registration.waiting && navigator.serviceWorker.controller) setWaitingWorker(registration.waiting)
      registration.addEventListener('updatefound', () => {
        const worker = registration.installing
        worker?.addEventListener('statechange', () => {
          if (worker.state === 'installed' && navigator.serviceWorker.controller) setWaitingWorker(worker)
        })
      })
    }).catch(() => {})
    return () => navigator.serviceWorker.removeEventListener('controllerchange', onControllerChange)
  }, [])

  function activateUpdate() {
    if (!waitingWorker) return
    reloadAfterUpdate.current = true
    waitingWorker.postMessage({ type: 'SKIP_WAITING' })
  }
  return { updateReady: Boolean(waitingWorker), activateUpdate }
}
