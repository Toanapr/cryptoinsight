import { createBrowserRouter, Navigate } from 'react-router'
import { AppLayout } from './components/app-layout'
import { ConnectionCheckPage } from './pages/connection-check-page'
import { RouteErrorPage } from './pages/route-error-page'
import { appSections, CONNECTION_CHECK_PATH } from './sections'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    errorElement: <RouteErrorPage />,
    children: [
      { index: true, element: <Navigate to={CONNECTION_CHECK_PATH} replace /> },
      { path: CONNECTION_CHECK_PATH, element: <ConnectionCheckPage /> },
      ...appSections.map(({ path, element }) => ({ path, element })),
    ],
  },
])
