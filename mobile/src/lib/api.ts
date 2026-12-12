/**
 * Cliente HTTP do Solvo: JWT com renovação automática do access token.
 *
 * O endereço vem de EXPO_PUBLIC_API_URL (ver .env.example). No emulador
 * Android, "localhost" do computador é 10.0.2.2.
 */
import Constants from 'expo-constants';
import { Platform } from 'react-native';

import { storage } from './storage';

const PRIVATE = /^https?:\/\/(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/;
const IP_OR_LOCAL = /^(\d{1,3}(\.\d{1,3}){3}|localhost)$/;

/**
 * Em desenvolvimento, se a API configurada for um endereço da rede local,
 * usa o mesmo IP de onde o telemóvel carregou a app (servidor do Expo),
 * porta 8000. Assim, quando o hotspot dá outro IP ao computador, a app
 * continua a encontrar o backend sem editar o .env.
 */
function resolveApiUrl(): string {
  const configured = process.env.EXPO_PUBLIC_API_URL;
  const devHost = Constants.expoConfig?.hostUri?.split(':')[0];
  if (__DEV__ && devHost && IP_OR_LOCAL.test(devHost) && (!configured || PRIVATE.test(configured))) {
    return `http://${devHost}:8000`;
  }
  return (configured ?? 'http://localhost:8000').replace(/\/$/, '');
}

export const API_URL = resolveApiUrl();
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

  const method = opts.method ?? (opts.body !== undefined ? 'POST' : 'GET');
  let res: { status: number; ok: boolean; text: () => Promise<string> };
  try {
    res = isForm && Platform.OS !== 'web'
      ? await sendMultipartNative(url.toString(), method, headers, opts.body as FormData)
      : await fetch(url.toString(), {
          method,
          headers,
          body: isForm ? (opts.body as FormData) : opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
        });
  } catch (err) {
    if (__DEV__) console.warn(`[api] ${method} ${url} falhou antes de chegar ao servidor:`, err);
    throw new ApiError(0, __DEV__
      ? `Sem ligação ao servidor (${API_URL}). Confirma que o Docker está a correr e que o telemóvel está na mesma rede.`
      : 'Sem ligação. Verifica a tua internet e tenta outra vez.');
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
      : __DEV__
        ? `${API_URL} não respondeu como a API do Solvo (HTTP ${res.status}). Outro serviço está nesse endereço.`
        : `Resposta inesperada do servidor (erro ${res.status}).`);
  }
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export function wsUrl(path: string) {
  return `${API_URL.replace(/^http/, 'ws')}${path}?token=${accessToken ?? ''}`;
}

if (__DEV__) console.log('[api] API_URL =', API_URL);

/**
 * Envio de ficheiros (multipart) no iOS/Android.
 *
 * No Expo SDK 58 o `fetch` global é o `expo/fetch`, que NÃO aceita partes do
 * FormData no formato do React Native `{ uri, name, type }` (só Blob/bytes):
 * o pedido falhava antes de sair do telemóvel. O XMLHttpRequest continua a
 * ser o do React Native, que lê o ficheiro directamente do disco no lado
 * nativo e faz streaming — sem carregar a imagem para a memória do JS.
 */
function sendMultipartNative(url: string, method: string, headers: Record<string, string>, body: FormData) {
  return new Promise<{ status: number; ok: boolean; text: () => Promise<string> }>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(method, url);
    // Não definir Content-Type: o XHR acrescenta o boundary do multipart.
    Object.entries(headers).forEach(([k, v]) => xhr.setRequestHeader(k, v));
    xhr.timeout = 60_000;
    xhr.onload = () => {
      const text = xhr.responseText ?? '';
      resolve({ status: xhr.status, ok: xhr.status >= 200 && xhr.status < 300, text: async () => text });
    };
    xhr.onerror = () => reject(new TypeError('Falha de rede no envio do ficheiro'));
    xhr.ontimeout = () => reject(new TypeError('O envio demorou demasiado'));
    xhr.send(body);
  });
}
