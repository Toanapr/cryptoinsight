import { useCallback, useEffect, useState } from 'react'
import { isErrorMessage, parseServerMessage, type ServerMessage } from '../api/ws-messages'

const BASE_RETRY_MS = 1_000
const MAX_RETRY_MS = 30_000

export type GatewayConnectionState =
  | { phase: 'connecting'; attempt: number }
  | { phase: 'open'; openedAt: Date }
  | { phase: 'waiting'; reason: string; retryAt: Date }

export interface GatewayConnection {
  state: GatewayConnectionState
  lastMessage: ServerMessage | null
  lastServerError: string | null
  reconnectNow: () => void
}

/**
 * Keeps a WebSocket open to `url`, reconnecting with exponential backoff after it drops.
 * `reconnectNow` skips the remaining wait and starts a fresh connection immediately.
 */
export function useGatewayConnection(url: string): GatewayConnection {
  const [state, setState] = useState<GatewayConnectionState>({ phase: 'connecting', attempt: 1 })
  const [lastMessage, setLastMessage] = useState<ServerMessage | null>(null)
  const [lastServerError, setLastServerError] = useState<string | null>(null)
  const [generation, setGeneration] = useState(0)

  useEffect(() => {
    let socket: WebSocket | null = null
    let retryTimer: ReturnType<typeof setTimeout> | undefined
    let failedAttempts = 0
    let disposed = false

    const scheduleRetry = (reason: string) => {
      failedAttempts += 1
      const delay = Math.min(MAX_RETRY_MS, BASE_RETRY_MS * 2 ** (failedAttempts - 1))
      setState({ phase: 'waiting', reason, retryAt: new Date(Date.now() + delay) })
      retryTimer = setTimeout(connect, delay)
    }

    function connect() {
      setState({ phase: 'connecting', attempt: failedAttempts + 1 })
      try {
        socket = new WebSocket(url)
      } catch (error) {
        scheduleRetry(`Could not open the socket: ${String(error)}`)
        return
      }
      socket.onopen = () => {
        failedAttempts = 0
        setState({ phase: 'open', openedAt: new Date() })
      }
      socket.onmessage = (event: MessageEvent) => {
        if (typeof event.data !== 'string') return
        const message = parseServerMessage(event.data)
        if (message === null) return
        setLastMessage(message)
        if (isErrorMessage(message)) setLastServerError(message.data.message)
      }
      // A failed connection always fires `close` after `error`; the retry is scheduled there.
      socket.onclose = (event: CloseEvent) => {
        socket = null
        if (disposed) return
        const detail = event.reason ? `: ${event.reason}` : ''
        scheduleRetry(`Connection closed (code ${event.code}${detail})`)
      }
    }

    connect()

    return () => {
      disposed = true
      clearTimeout(retryTimer)
      if (socket !== null) {
        socket.onopen = null
        socket.onmessage = null
        socket.onclose = null
        socket.close()
      }
    }
  }, [url, generation])

  const reconnectNow = useCallback(() => setGeneration((value) => value + 1), [])

  return { state, lastMessage, lastServerError, reconnectNow }
}
