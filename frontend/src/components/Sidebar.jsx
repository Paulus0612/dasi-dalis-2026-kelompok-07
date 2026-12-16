import { Fragment } from 'react'
import '../styles/sidebar.css'

export default function Sidebar({
  items,
  Icon,
  activeNav,
  activeSection,
  expandedMenu,
  open,
  collapsed,
  onToggleCollapsed,
  onToggleGroup,
  onNavigate,
}) {
  const toggleLabel = collapsed ? 'Perluas sidebar' : 'Ringkas sidebar'

  return (
    <aside id="nexa-sidebar" className={`sidebar nexa-sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
        <div className="brand-copy"><strong>Diarrhea</strong><span>Analytics</span></div>
      </div>

      <nav className="navigation" aria-label="Navigasi utama">
        <p className="nav-heading">WORKSPACE</p>
        {items.map((item) => {
          const expanded = expandedMenu === item.label
          const active = activeNav === item.label

          return (
            <Fragment key={item.label}>
              {item.label === 'Data Visualization' && (
                <p className="nav-heading nexa-nav-divider">ANALYTICS</p>
              )}
              {item.children ? (
                <div className="nav-group">
                  <button
                    type="button"
                    className={active ? 'nav-item active' : 'nav-item'}
                    onClick={() => onToggleGroup(item.label)}
                    aria-label={item.label}
                    aria-expanded={expanded}
                    aria-controls={item.submenuId}
                    title={item.label}
                  >
                    <Icon name={item.icon} />
                    <span className="nav-label">{item.label}</span>
                    <span className={`nav-chevron ${expanded ? 'expanded' : ''}`}>
                      <Icon name="chevron" size={16} />
                    </span>
                  </button>
                  <div
                    id={item.submenuId}
                    className={`nav-submenu ${expanded ? 'open' : ''}`}
                    aria-hidden={!expanded}
                  >
                    <div className="nav-submenu-inner">
                      {item.children.map((section) => {
                        const current = activeSection === section.label
                        return (
                          <button
                            type="button"
                            key={section.label}
                            className={current ? 'nav-submenu-item active' : 'nav-submenu-item'}
                            onClick={() => onNavigate(item, section.label)}
                            aria-current={current ? 'page' : undefined}
                            tabIndex={expanded ? 0 : -1}
                          >
                            <Icon name={section.icon} size={15} />
                            <span>{section.displayLabel || section.label}</span>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  className={active ? 'nav-item active' : 'nav-item'}
                  onClick={item.disabled ? undefined : () => onNavigate(item)}
                  disabled={item.disabled}
                  aria-label={item.disabled ? `${item.label} (belum tersedia)` : item.label}
                  aria-current={active ? 'page' : undefined}
                  title={item.disabled ? 'Laporan belum tersedia' : item.label}
                >
                  <Icon name={item.icon} />
                  <span className="nav-label">{item.label}</span>
                </button>
              )}
            </Fragment>
          )
        })}
      </nav>

      {import.meta.env.VITE_DASHBOARD_LOGIN === 'true' && (
        <form method="post" action="/logout">
          <button className="nav-item" type="submit" aria-label="Keluar" title="Keluar">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M10 12h11m-5-5 5 5-5 5" />
            </svg>
            <span className="nav-label">Keluar</span>
          </button>
        </form>
      )}
      <div className="sidebar-footer">
        <div className="profile-avatar" aria-hidden="true">07</div>
        <div className="profile-copy">
          <strong>Kelompok 07</strong>
          <span>Data Team</span>
        </div>
      </div>

      <button
        type="button"
        className="nexa-sidebar-toggle"
        onClick={onToggleCollapsed}
        aria-label={toggleLabel}
        aria-controls="nexa-sidebar"
        aria-expanded={!collapsed}
        title={toggleLabel}
      >
        <span className="nexa-toggle-icon"><Icon name="chevron" size={18} /></span>
        <span className="nexa-toggle-label">{toggleLabel}</span>
      </button>
    </aside>
  )
}
