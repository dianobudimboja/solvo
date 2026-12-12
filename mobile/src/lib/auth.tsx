import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import { api, clearTokens, loadTokens, saveTokens, setSessionExpiredHandler } from './api';
import type { User } from './types';

type VerifyResult = { access: string; refresh: string; is_new: boolean; user: User };

type AuthState = {
  ready: boolean;
  user: User | null;
  requestCode: (phone: string) => Promise<void>;
  verifyCode: (phone: string, code: string) => Promise<VerifyResult>;
  refreshUser: () => Promise<void>;
  /** Substitui o utilizador em memória (ex.: depois de mudar a foto). */
  setUser: (user: User) => void;
  updateUser: (patch: Partial<Pick<User, 'name'>>) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState<User | null>(null);

  const refreshUser = useCallback(async () => {
    setUser(await api<User>('/me/'));
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => setUser(null));
    (async () => {
      try {
        if (await loadTokens()) await refreshUser();
      } catch {
        await clearTokens();
      } finally {
        setReady(true);
      }
    })();
  }, [refreshUser]);

  const value = useMemo<AuthState>(
    () => ({
      ready,
      user,
      requestCode: async (phone) => {
        await api('/auth/otp/request/', { body: { phone } });
      },
      verifyCode: async (phone, code) => {
        const res = await api<VerifyResult>('/auth/otp/verify/', { body: { phone, code } });
        await saveTokens(res.access, res.refresh);
        setUser(res.user);
        return res;
      },
      refreshUser,
      setUser,
      updateUser: async (patch) => {
        setUser(await api<User>('/me/', { method: 'PATCH', body: patch }));
      },
      signOut: async () => {
        await clearTokens();
        setUser(null);
      },
    }),
    [ready, user, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth fora do AuthProvider');
  return ctx;
}
