import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiFetch, BackendNotImplementedError, HttpApiError } from '@/lib/api';

describe('API client error message handling', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('preserves structured 503 JSON error messages instead of throwing NYI', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          code: 'HTTP_503',
          message: 'Unable to send verification email via SMTP. Check SMTP settings.',
          request_id: 'req-smtp-1',
        }),
        { status: 503, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    await expect(apiFetch('/api/v1/auth/signup', { method: 'POST', body: {} })).rejects.toMatchObject({
      name: 'HttpApiError',
      status: 503,
      code: 'HTTP_503',
      message: 'Unable to send verification email via SMTP. Check SMTP settings.',
      requestId: 'req-smtp-1',
    });
  });

  it('still throws BackendNotImplementedError for 404, 502, and non-JSON 503', async () => {
    for (const resp of [
      new Response('Not Found', { status: 404 }),
      new Response('Bad Gateway', { status: 502 }),
      new Response('Service Unavailable', { status: 503 }),
    ]) {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(resp);
      await expect(apiFetch('/api/v1/missing')).rejects.toBeInstanceOf(BackendNotImplementedError);
    }
    expect(HttpApiError).toBeDefined();
  });

  it('formats FastAPI 422 validation detail arrays into readable messages', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          detail: [
            { loc: ['body', 'username'], msg: 'String should have at least 3 characters' },
            { loc: ['body', 'email'], msg: 'Field required' },
          ],
        }),
        { status: 422, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    await expect(apiFetch('/api/v1/auth/signup', { method: 'POST', body: {} })).rejects.toMatchObject({
      name: 'HttpApiError',
      status: 422,
      message: 'username: String should have at least 3 characters; email: Field required',
    });
  });

  it('extracts string detail and standard ApiErrorResponse payloads', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'Invalid verification code' }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
    await expect(apiFetch('/api/v1/auth/otp/verify', { method: 'POST', body: {} })).rejects.toMatchObject({
      status: 400,
      message: 'Invalid verification code',
    });
  });
});
