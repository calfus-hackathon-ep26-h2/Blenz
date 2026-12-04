import { createContext, useContext, useMemo, useState } from 'react';
import { api } from '../services/api';
import { can as roleCan } from '../config/roles';

const AuthContext = createContext(null);
const STORAGE_KEY = 'legisgenie.session';

const readSession = () => {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY)); } catch { return null; }
};

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession);

  const value = useMemo(() => ({
    user: session?.user ?? null,
    isAuthenticated: !!session,
    login: async (email, password) => {
      const result = await api.login(email, password);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(result));
      setSession(result);
    },
    logout: () => {
      localStorage.removeItem(STORAGE_KEY);
      setSession(null);
    },
    can: (permission) => roleCan(session?.user?.role, permission),
  }), [session]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
