import { NavLink } from 'react-router-dom';
import { NAV_SECTIONS } from '../../config/navigation';
import { useAuth } from '../../context/AuthContext';
import DomainSwitcher from './DomainSwitcher';

export default function Sidebar() {
  const { user } = useAuth();

  return (
    <aside className="lg-sidebar flex flex-col gap-4 px-3 py-4">
      <DomainSwitcher />

      <nav className="flex flex-col gap-1 flex-1">
        {NAV_SECTIONS.map((section, i) => {
          const items = section.items.filter((item) => !item.roles || item.roles.includes(user.role));
          if (!items.length) return null;
          return (
            <div key={i} className={`flex flex-col gap-1 ${section.bottom ? 'mt-auto' : ''}`}>
              {section.title && <div className="lg-nav-title px-2 mt-3 mb-1">{section.title}</div>}
              {items.map((item) => (
                <NavLink key={item.path} to={item.path} className="lg-nav-link">
                  <i className={`bi ${item.icon}`} />
                  {item.label}
                </NavLink>
              ))}
            </div>
          );
        })}
      </nav>
    </aside>
  );
}
