import type { paths } from './schema'

export type HealthResponse =
  paths['/api/health']['get']['responses'][200]['content']['application/json']

export class ApiError extends Error {
  readonly status: number | null

  constructor(message: string, status: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function isHealthResponse(value: unknown): value is HealthResponse {
  if (typeof value !== 'object' || value === null) return false
  const { status, postgres, redis, workers } = value as Record<string, unknown>
  return (
    (status === 'ok' || status === 'degraded') &&
    typeof postgres === 'boolean' &&
    typeof redis === 'boolean' &&
    typeof workers === 'number' &&
    Number.isInteger(workers) &&
    workers >= 0
  )
}

/**
 * Calls GET /api/health. Resolves with the report (also when the backend marks itself
 * degraded with a non-2xx status) and rejects with ApiError when no valid report arrives.
 * An aborted request rejects with the original AbortError.
 */
export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  let response: Response
  try {
    response = await fetch('/api/health', { headers: { Accept: 'application/json' }, signal })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError('Network error: the backend could not be reached.')
  }

  let body: unknown = undefined
  try {
    body = await response.json()
  } catch (error) {
    if (signal?.aborted) throw error
    // Non-JSON body (for example a proxy error page); reported below.
  }

  if (isHealthResponse(body)) return body
  if (!response.ok) {
    const statusText = response.statusText ? ` ${response.statusText}` : ''
    throw new ApiError(`Backend responded with HTTP ${response.status}${statusText}.`, response.status)
  }
  throw new ApiError('Backend returned a health response in an unexpected format.', response.status)
}
