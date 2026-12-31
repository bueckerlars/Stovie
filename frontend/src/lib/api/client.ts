import { toApiError } from './errors';

// shortcut: handwritten client, switch to OpenAPI codegen once backend schema stabilises
export const API_BASE = '/api/v1';
const MUTATING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

export type RequestOptions = {
  method?: string;
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  signal?: AbortSignal;
};

type Fetch = typeof fetch;

// The session store registers here: called when a request is 401 and the refresh failed too.
let onUnauthorized: (() => void) | undefined;
export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler;
}

function csrfToken(): string | undefined {
  if (typeof document === 'undefined') return undefined;
  const match = document.cookie.match(/(?:^|;\s*)csrf=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : undefined;
}

export function createClient(fetchImpl: Fetch = (...args) => fetch(...args)) {
  // One refresh at a time: parallel 401s all await the same promise.
  let refreshing: Promise<boolean> | null = null;

  function send(path: string, { method = 'GET', body, query, signal }: RequestOptions) {
    const url = new URL(API_BASE + path, 'http://localhost');
    for (const [key, value] of Object.entries(query ?? {})) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
    const headers: Record<string, string> = {
      Accept: 'application/json, application/problem+json'
    };
    const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
    if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
    const token = MUTATING.has(method) ? csrfToken() : undefined;
    if (token) headers['X-CSRF-Token'] = token;
    return fetchImpl(url.pathname + url.search, {
      method,
      headers,
      credentials: 'include',
      body: body === undefined ? undefined : isForm ? (body as FormData) : JSON.stringify(body),
      signal
    });
  }

  function refresh(): Promise<boolean> {
    refreshing ??= send('/auth/refresh', { method: 'POST' })
      .then((response) => response.ok)
      .catch(() => false)
      .finally(() => {
        refreshing = null;
      });
    return refreshing;
  }

  /** The successful response; renews an expired session first. */
  async function fetchOk(path: string, options: RequestOptions = {}): Promise<Response> {
    let response = await send(path, options);
    // Never refresh for the auth endpoints themselves (avoids loops on bad credentials).
    if (response.status === 401 && !path.startsWith('/auth/')) {
      if (await refresh()) response = await send(path, options);
      if (response.status === 401) onUnauthorized?.();
    }
    if (!response.ok) throw await toApiError(response);
    return response;
  }

  async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const response = await fetchOk(path, options);
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  }

  return { request, fetchOk };
}

export const client = createClient();
