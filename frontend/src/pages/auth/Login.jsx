import { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { MOCK_USERS } from '../../data/mock/users';
import { ROLES } from '../../config/roles';

export default function Login() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (isAuthenticated) return <Navigate to="/dashboard" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(email, password);
      navigate(location.state?.from?.pathname ?? '/dashboard', { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <div className="lg-login-bg flex items-center justify-center p-3">
      <div style={{ width: 420, maxWidth: '100%' }}>
        <div className="flex items-center justify-center gap-2 mb-4">
          <div className="lg-logo-mark">L</div>
          <span className="fw-bold fs-4">LegisGenie</span>
        </div>

        <form className="lg-card p-4" onSubmit={submit}>
          <h1 className="h5 fw-bold mb-1">Sign in</h1>
          <p className="text-muted mb-3">Compliance scanning for your IT estate.</p>

          {error && <div className="alert alert-danger py-2">{error}</div>}

          <label className="form-label fw-semibold" htmlFor="email">Email</label>
          <input id="email" type="email" className="form-control mb-3" value={email} onChange={(e) => setEmail(e.target.value)} required autoFocus />
          <label className="form-label fw-semibold" htmlFor="password">Password</label>
          <input id="password" type="password" className="form-control mb-4" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <button className="btn btn-primary w-100" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        </form>

        <div className="lg-card mt-3 p-3">
          <div className="lg-nav-title mb-2">Test accounts (click to fill)</div>
          {MOCK_USERS.map((u) => (
            <button
              key={u.id}
              type="button"
              className="btn btn-light w-100 text-start mb-1 flex justify-between"
              onClick={() => { setEmail(u.email); setPassword(u.password); }}
            >
              <span>{u.email}</span>
              <span className="text-muted fw-normal">{ROLES[u.role].label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
