import { useCallback, useEffect, useState } from 'react'
import { ApiError, fetchHealth, type HealthResponse } from '../api/health'

export type HealthCheckState =
  | { phase: 'loading' }
  | { phase: 'success'; report: HealthResponse; checkedAt: Date }
  | { phase: 'failure'; message: string; checkedAt: Date }

/** Runs the health check on mount and whenever `retry` is called. */
export function useHealthCheck(): { state: HealthCheckState; retry: () => void } {
  const [state, setState] = useState<HealthCheckState>({ phase: 'loading' })
  const [requestId, setRequestId] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    fetchHealth(controller.signal).then(
      (report) => setState({ phase: 'success', report, checkedAt: new Date() }),
      (error: unknown) => {
        if (controller.signal.aborted) return
        const message =
          error instanceof ApiError ? error.message : `Unexpected error: ${String(error)}`
        setState({ phase: 'failure', message, checkedAt: new Date() })
      },
    )
    return () => controller.abort()
  }, [requestId])

  const retry = useCallback(() => {
    setState({ phase: 'loading' })
    setRequestId((id) => id + 1)
  }, [])

  return { state, retry }
}
