import { isRouteErrorResponse, Link, useRouteError } from 'react-router'

export function RouteErrorPage() {
  const error = useRouteError()
  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'Unknown error'

  return (
    <main className="app-main">
      <h1>Something went wrong</h1>
      <p role="alert">{message}</p>
      <Link to="/">Back to the start page</Link>
    </main>
  )
}
