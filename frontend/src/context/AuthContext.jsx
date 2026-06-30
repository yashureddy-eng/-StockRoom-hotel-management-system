import { createContext, useContext, useMemo, useState } from 'react';
import { authAPI } from '../api/index';
import { clearAuth, getUser, isAuthenticated, setAuth } from '../api/authStorage';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getUser());
  const [authenticated, setAuthenticated] = useState(() => isAuthenticated());

  const login = async (credentials) => {
    try {
      const resp = await authAPI.login(credentials);
      const data = resp.data;
      // Debug logging to help trace login issues in browser console
      console.debug('Auth login response:', data);

      if (!data?.access || !data?.user) {
        throw new Error('Login response missing tokens or user data');
      }

      setAuth({
        access: data.access,
        refresh: data.refresh,
        user: data.user,
      });
      setUser(data.user);
      setAuthenticated(true);
      return data.user;
    } catch (err) {
      console.error('Auth login error:', err, err?.response?.data || err?.message);
      throw err;
    }
  };

  const logout = () => {
    clearAuth();
    setUser(null);
    setAuthenticated(false);
  };

  const value = useMemo(
    () => ({
      user,
      authenticated,
      login,
      logout,
      role: user?.role ?? null,
      isAdmin: user?.role === 'admin',
      isManager: user?.role === 'manager',
      isChef: user?.role === 'chef',
      isKitchenStaff: user?.role === 'kitchen_staff',
      isWaiter: user?.role === 'waiter',
      isStaff: user?.role === 'staff',
    }),
    [user, authenticated],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
