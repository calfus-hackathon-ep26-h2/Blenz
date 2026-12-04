import { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { DEFAULT_MODULE_ID, MODULES, MODULE_SECTIONS, modulePath } from '../../config/modules';
import { SETTINGS_LINK } from '../../config/navigation';
import { useAuth } from '../../context/AuthContext';

const allowed = (item, role) => !item.roles || item.roles.includes(role);

export default function Sidebar() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const activeModule = pathname.match(/^\/m\/([^/]+)/)?.[1] ?? DEFAULT_MODULE_ID;
  const sections = MODULE_SECTIONS.filter((s) => allowed(s, user.role));
  const [expanded, setExpanded] = useState(() => new Set([activeModule]));

  useEffect(() => {
    setExpanded((prev) => (prev.has(activeModule) ? prev : new Set(prev).add(activeModule)));
  }, [activeModule]);

  const toggle = (id) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <aside className="lg-sidebar flex flex-col gap-4 px-3 py-4">
      <nav className="flex flex-col gap-1" aria-label="Modules">
        <div className="lg-nav-title px-2 mb-1">Modules</div>
        {MODULES.map((m) => {
          const isOpen = expanded.has(m.id);
          return (
            <div key={m.id} className="flex flex-col">
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  className="lg-nav-toggle"
                  aria-expanded={isOpen}
                  aria-label={`${isOpen ? 'Collapse' : 'Expand'} ${m.label}`}
                  onClick={() => toggle(m.id)}
                >
                  <i className={`bi ${isOpen ? 'bi-chevron-down' : 'bi-chevron-right'}`} />
                </button>
                <NavLink to={modulePath(m.id)} className="lg-nav-link flex-grow-1">
                  <i className={`bi ${m.icon}`} />
                  {m.label}
                </NavLink>
              </div>
              {isOpen && (
                <div className="lg-nav-tree flex flex-col gap-1">
                  {sections.map((s) => (
                    <NavLink key={s.key} to={modulePath(m.id, s.key)} className="lg-nav-link lg-nav-sub">
                      <i className={`bi ${s.icon}`} />
                      {s.label}
                    </NavLink>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      {allowed(SETTINGS_LINK, user.role) && (
        <nav className="flex flex-col gap-1 mt-auto">
          <NavLink to={SETTINGS_LINK.path} className="lg-nav-link">
            <i className={`bi ${SETTINGS_LINK.icon}`} />
            {SETTINGS_LINK.label}
          </NavLink>
        </nav>
      )}
    </aside>
  );
}
