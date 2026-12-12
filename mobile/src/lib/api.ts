/**
 * Cliente HTTP do Solvo: JWT com renovação automática do access token.
 *
 * O endereço vem de EXPO_PUBLIC_API_URL (ver .env.example). No emulador
 * Android, "localhost" do computador é 10.0.2.2.
 */
import { storage } from './storage';

export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(/\/$/, '');
const KEYS = { access: 'solvo.access', refresh: 'solvo.refresh' };

let accessToken: string | null = null;
let refreshToken: string | null = null;
let onSessionExpired: (() => void) | null = null;

export async function loadTokens() {
  accessToken = await storage.get(KEYS.access);
  refreshToken = await storage.get(KEYS.refresh);
  return Boolean(refreshToken);
}

export async function saveTokens(access: string, refresh: string) {
  accessToken = access;
  refreshToken = refresh;
  await storage.set(KEYS.access, access);
  await storage.set(KEYS.refresh, refresh);
}

export async function clearTokens() {
  accessToken = refreshToken = null;
  await storage.remove(KEYS.access);
  await storage.remove(KEYS.refresh);
}

export function getAccessToken() {
  return accessToken;
}

export function setSessionExpiredHandler(fn: () => void) {
  onSessionExpired = fn;
}

export class ApiError extends Error {
  constructor(public status: number, public data: unknown) {
    super(humanize(data) ?? `Erro ${status}`);
  }
}

/** Transforma a resposta de erro do DRF numa frase para o utilizador. */
function humanize(data: unknown): string | null {
  if (!data) return null;
  if (typeof data === 'string') return data;
  if (Array.isArray(data)) return humanize(data[0]);
  if (typeof data === 'object') {
    const obj = data as Record<string, unknown>;
    if (obj.detail) return humanize(obj.detail);
    const first = Object.values(obj)[0];
    return humanize(first);
  }
  return null;
}

let refreshing: Promise<boolean> | null = null;

async function refreshAccess(): Promise<boolean> {
  if (!refreshToken) return false;
  refreshing ??= (async () => {
    try {
      const res = await fetch(`${API_URL}/api/v1/auth/token/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh: refreshToken }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      await saveTokens(data.access, data.refresh ?? refreshToken!);
      return true;
    } catch {
      return false;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

type Options = { method?: string; body?: unknown; query?: Record<string, string | number | undefined> };

export async function api<T>(path: string, opts: Options = {}, retry = true): Promise<T> {
  const url = new URL(`${API_URL}/api/v1${path}`);
  Object.entries(opts.query ?? {}).forEach(([k, v]) => v !== undefined && v !== '' && url.searchParams.set(k, String(v)));

  const isForm = typeof FormData !== 'undefined' && opts.body instanceof FormData;
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (!isForm && opts.body !== undefined) headers['Content-Type'] = 'application/json';
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;

  let res: Response;
  try {
    res = await fetch(url.toString(), {
      method: opts.method ?? (opts.body !== undefined ? 'POST' : 'GET'),
      headers,
      body: isForm ? (opts.body as FormData) : opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new ApiError(0, 'Sem ligação. Verifica a tua internet e tenta outra vez.');
  }

  if (res.status === 401 && retry && refreshToken) {
    if (await refreshAccess()) return api<T>(path, opts, false);
    await clearTokens();
    onSessionExpired?.();
  }
  const text = await res.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // Resposta que não é JSON (página de erro HTML, proxy, endereço errado).
    if (__DEV__) console.warn(`[api] ${res.status} ${url} devolveu não-JSON:`, text.slice(0, 300));
    throw new ApiError(res.status, res.status >= 500
      ? `O servidor teve um problema (erro ${res.status}). Tenta outra vez dentro de momentos.`
      : `Resposta inesperada do servidor (erro ${res.status}). Confirma o endereço da API.`);
  }
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export function wsUrl(path: string) {
  return `${API_URL.replace(/^http/, 'ws')}${path}?token=${accessToken ?? ''}`;
}
