import { NavLink, Outlet } from 'react-router'
import { appSections, CONNECTION_CHECK_PATH } from '../sections'

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? 'nav-link nav-link-active' : 'nav-link'

export function AppLayout() {
  return (
    <div className="app">
      <header className="app-header">
        <span className="app-title">Crypto Strategy Lab</span>
        <nav className="app-nav" aria-label="Main">
          {appSections.map(({ path, label }) => (
            <NavLink key={path} to={path} className={navLinkClass}>
              {label}
            </NavLink>
          ))}
        </nav>
        <NavLink to={CONNECTION_CHECK_PATH} className={navLinkClass}>
          Connection
        </NavLink>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
