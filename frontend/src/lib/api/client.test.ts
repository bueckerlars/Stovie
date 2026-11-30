import { describe, expect, it, vi } from 'vitest';
import { createClient } from './client';
import { ApiError } from './errors';

const json = (status: number, body: unknown, type = 'application/json') =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': type } });

describe('api client', () => {
  it('refreshes once for parallel 401s, then retries each request', async () => {
    let authorized = false;
    const fetchMock = vi.fn(async (url: string) => {
      if (url === '/api/v1/auth/refresh') {
        authorized = true;
        return json(200, {});
      }
      return authorized ? json(200, { ok: url }) : json(401, { title: 'Unauthorized' });
    });
    const { request } = createClient(fetchMock as unknown as typeof fetch);

    const results = await Promise.all([request('/a'), request('/b'), request('/c')]);

    expect(results).toEqual([{ ok: '/api/v1/a' }, { ok: '/api/v1/b' }, { ok: '/api/v1/c' }]);
    const refreshes = fetchMock.mock.calls.filter(([url]) => url === '/api/v1/auth/refresh');
    expect(refreshes).toHaveLength(1);
  });

  it('does not retry forever when the refresh fails', async () => {
    const fetchMock = vi.fn(async () => json(401, { title: 'Unauthorized' }));
    const { request } = createClient(fetchMock as unknown as typeof fetch);
    await expect(request('/a')).rejects.toMatchObject({ status: 401 });
    expect(fetchMock).toHaveBeenCalledTimes(2); // request + refresh
  });

  it('parses problem+json into ApiError', async () => {
    const fetchMock = vi.fn(async () =>
      json(
        409,
        { title: 'Conflict', detail: 'Gibt es schon', status: 409 },
        'application/problem+json'
      )
    );
    const { request } = createClient(fetchMock as unknown as typeof fetch);
    const error = (await request('/x', { method: 'GET' }).catch((e) => e)) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe('Gibt es schon');
    expect(error.problem.title).toBe('Conflict');
  });

  it('sends the csrf cookie as X-CSRF-Token on mutating requests only', async () => {
    document.cookie = 'csrf=abc123';
    const fetchMock = vi.fn(async () => json(200, {}));
    const { request } = createClient(fetchMock as unknown as typeof fetch);
    await request('/x', { method: 'POST', body: { a: 1 } });
    await request('/x');
    const [post, get] = (fetchMock.mock.calls as unknown as [string, RequestInit][]).map(
      ([, init]) => init
    );
    expect((post.headers as Record<string, string>)['X-CSRF-Token']).toBe('abc123');
    expect(post.credentials).toBe('include');
    expect((get.headers as Record<string, string>)['X-CSRF-Token']).toBeUndefined();
  });
});
