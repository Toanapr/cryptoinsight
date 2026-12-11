import type { ReactElement } from 'react'
import { ChartPage } from './pages/chart-page'
import { LeaderboardPage } from './pages/leaderboard-page'
import { NewsPage } from './pages/news-page'
import { SearchPage } from './pages/search-page'

export interface AppSection {
  path: string
  label: string
  element: ReactElement
}

/**
 * Screens reachable from the navigation bar, in display order.
 * To plug in a real screen, replace the page component behind its entry (each page lives in
 * `src/pages/`); adding an entry here adds both the route and the navigation link.
 */
export const appSections: readonly AppSection[] = [
  { path: '/chart', label: 'Chart', element: <ChartPage /> },
  { path: '/search', label: 'Search', element: <SearchPage /> },
  { path: '/leaderboard', label: 'Leaderboard', element: <LeaderboardPage /> },
  { path: '/news', label: 'News', element: <NewsPage /> },
]

export const CONNECTION_CHECK_PATH = '/connection'
