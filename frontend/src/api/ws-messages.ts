// WebSocket wire protocol for the backend gateway at /ws.
// OpenAPI does not describe WebSocket traffic, so these types are written by hand.
// Field names stay snake_case, exactly as they appear on the wire.

export type ChannelName =
  | `candles:${string}:${string}:${string}` // candles:{exchange}:{symbol}:{timeframe}
  | `search:${string}` // search:{run_id}
  | `leaderboard:${string}:${string}:${string}` // leaderboard:{exchange}:{symbol}:{timeframe}
  | `news:${string}` // news:{coin}

export interface ClientMessage {
  action: 'subscribe' | 'unsubscribe'
  channel: ChannelName
}

/** Every server message has exactly these three fields; `type` tells how to read `data`. */
export interface ServerMessage<TType extends string = string, TData = unknown> {
  /** Null only on an error reply to a frame the server could not attribute to a channel. */
  channel: string | null
  type: TType
  data: TData
}

export type SubscribedMessage = ServerMessage<'subscribed', null>
export type UnsubscribedMessage = ServerMessage<'unsubscribed', null>
export type ErrorMessage = ServerMessage<'error', { message: string }>

/** Validates an incoming frame; returns null for anything that is not a protocol message. */
export function parseServerMessage(raw: string): ServerMessage | null {
  let value: unknown
  try {
    value = JSON.parse(raw)
  } catch {
    return null
  }
  if (typeof value !== 'object' || value === null || !('data' in value)) return null
  const { channel, type, data } = value as Record<string, unknown>
  if ((typeof channel !== 'string' && channel !== null) || typeof type !== 'string') return null
  return { channel, type, data }
}

export function isErrorMessage(message: ServerMessage): message is ErrorMessage {
  if (message.type !== 'error' || typeof message.data !== 'object' || message.data === null) {
    return false
  }
  return typeof (message.data as Record<string, unknown>).message === 'string'
}

/** Absolute URL of the gateway on the current origin (the Vite dev proxy forwards it). */
export function gatewayUrl(): string {
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
  return `${scheme}://${window.location.host}/ws`
}
