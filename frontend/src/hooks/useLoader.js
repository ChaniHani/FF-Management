import { useCallback, useEffect, useRef, useState } from 'react'

// Loads data with fetchFn(signal). Only the newest request counts: starting a new load,
// changing fetchFn or unmounting aborts the one in flight. reload() re-runs the same fetch.
export function useLoader(fetchFn) {
  const [state, setState] = useState({ data: [], loading: true, error: '' })
  const controllerRef = useRef(null)

  const load = useCallback(() => {
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller
    setState((prev) => ({ ...prev, loading: true }))

    fetchFn(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setState({ data, loading: false, error: '' })
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setState((prev) => ({ ...prev, loading: false, error: err.message }))
        }
      })
  }, [fetchFn])

  useEffect(() => {
    load()
    return () => controllerRef.current?.abort()
  }, [load])

  return { ...state, reload: load }
}
