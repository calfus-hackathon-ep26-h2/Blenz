import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ROLES } from '../../config/roles';

export default function ProfileMenu() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const initials = user.name.split(' ').map((p) => p[0]).slice(0, 2).join('');

  return (
    <div className="relative" ref={ref}>
      <button type="button" className="flex items-center gap-2 border-0 bg-transparent" onClick={() => setOpen((o) => !o)}>
        <div className="lg-avatar">{initials}</div>
        <div className="text-start d-none d-md-block" style={{ lineHeight: 1.2 }}>
          <div className="fw-semibold">{user.name}</div>
          <small className="text-muted">{ROLES[user.role].label}</small>
        </div>
        <i className="bi bi-chevron-down text-muted" />
      </button>
      {open && (
        <div className="lg-menu">
          <div className="lg-menu-item flex-col items-start" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 0 }}>
            <strong>{user.name}</strong>
            <small className="text-muted">{user.email}</small>
          </div>
          <hr className="my-1" />
          <button type="button" onClick={() => { logout(); navigate('/login'); }}>
            <i className="bi bi-box-arrow-right" /> Sign out
          </button>
        </div>
      )}
    </div>
  );
}
