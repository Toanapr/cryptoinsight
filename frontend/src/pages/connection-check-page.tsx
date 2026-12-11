import { gatewayUrl } from '../api/ws-messages'
import { useGatewayConnection, type GatewayConnectionState } from '../hooks/use-gateway-connection'
import { useHealthCheck, type HealthCheckState } from '../hooks/use-health-check'

const GATEWAY_URL = gatewayUrl()

const formatTime = (date: Date) => date.toLocaleTimeString()
const yesNo = (value: boolean) => (value ? 'connected' : 'unavailable')

function HealthResult({ state }: { state: HealthCheckState }) {
  switch (state.phase) {
    case 'loading':
      return <p className="muted">Checking...</p>
    case 'failure':
      return (
        <div role="alert" className="status status-error">
          <p>{state.message}</p>
          <p className="muted">
            Make sure the backend is running on port 8000. Checked at {formatTime(state.checkedAt)}.
          </p>
        </div>
      )
    case 'success': {
      const { report } = state
      const tone = report.status === 'ok' ? 'status-ok' : 'status-warn'
      return (
        <div className={`status ${tone}`}>
          <dl>
            <dt>Status</dt>
            <dd>{report.status}</dd>
            <dt>PostgreSQL</dt>
            <dd>{yesNo(report.postgres)}</dd>
            <dt>Redis</dt>
            <dd>{yesNo(report.redis)}</dd>
            <dt>Workers</dt>
            <dd>{report.workers}</dd>
          </dl>
          <p className="muted">Checked at {formatTime(state.checkedAt)}.</p>
        </div>
      )
    }
  }
}

function GatewayResult({ state }: { state: GatewayConnectionState }) {
  switch (state.phase) {
    case 'connecting':
      return <p className="muted">Connecting (attempt {state.attempt})...</p>
    case 'open':
      return <p className="status status-ok">Connected since {formatTime(state.openedAt)}.</p>
    case 'waiting':
      return (
        <div role="alert" className="status status-error">
          <p>Disconnected. {state.reason}.</p>
          <p className="muted">Next attempt at {formatTime(state.retryAt)}.</p>
        </div>
      )
  }
}

export function ConnectionCheckPage() {
  const health = useHealthCheck()
  const gateway = useGatewayConnection(GATEWAY_URL)

  return (
    <section>
      <h1>Connection check</h1>

      <article className="card">
        <h2>
          REST API <code>GET /api/health</code>
        </h2>
        <HealthResult state={health.state} />
        <button type="button" onClick={health.retry} disabled={health.state.phase === 'loading'}>
          Check again
        </button>
      </article>

      <article className="card">
        <h2>
          WebSocket <code>/ws</code>
        </h2>
        <GatewayResult state={gateway.state} />
        {gateway.lastServerError !== null && (
          <p className="status status-warn">Last server error: {gateway.lastServerError}</p>
        )}
        {gateway.lastMessage !== null && (
          <p className="muted">
            Last message: <code>{gateway.lastMessage.type}</code>
            {gateway.lastMessage.channel !== null && (
              <>
                {' '}
                on <code>{gateway.lastMessage.channel}</code>
              </>
            )}
          </p>
        )}
        <button type="button" onClick={gateway.reconnectNow}>
          Reconnect now
        </button>
      </article>
    </section>
  )
}
