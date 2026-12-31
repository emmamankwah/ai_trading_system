/**
 * Same-origin API client with HttpOnly cookie auth, in-memory CSRF token,
 * Idempotency-Key support, and explicit Phase-6 NYI detection.
 */

let inMemoryCsrfToken: string | null = null;

export function setCsrfToken(token: string | null): void {
  inMemoryCsrfToken = token;
}

export function getCsrfToken(): string | null {
  return inMemoryCsrfToken;
}

export class BackendNotImplementedError extends Error {
  public readonly producerPhase: string;
  constructor(message: string, producerPhase = 'Phase 6') {
    super(message);
    this.name = 'BackendNotImplementedError';
    this.producerPhase = producerPhase;
  }
}

export class HttpApiError extends Error {
  public readonly status: number;
  public readonly code: string;
  public readonly requestId: string;

  constructor(status: number, code: string, message: string, requestId = 'none') {
    super(message);
    this.name = 'HttpApiError';
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

export interface ParsedApiError {
  hasStructuredBody: boolean;
  code: string;
  message: string;
  requestId: string;
}

export async function parseApiErrorPayload(res: Response): Promise<ParsedApiError> {
  let hasStructuredBody = false;
  let code = `HTTP_${res.status}`;
  let message = res.statusText || 'Request failed';
  let requestId = 'none';

  try {
    const errJson = (await res.json()) as {
      code?: unknown;
      message?: unknown;
      request_id?: unknown;
    };
    if (errJson && typeof errJson === 'object') {
      if (typeof errJson.code === 'string' && errJson.code) {
        code = errJson.code;
        hasStructuredBody = true;
      }
      if (typeof errJson.message === 'string' && errJson.message.trim()) {
        message = errJson.message;
        hasStructuredBody = true;
      }
      if (typeof errJson.request_id === 'string' && errJson.request_id) {
        requestId = errJson.request_id;
      }
    }
  } catch {
    // Non-JSON or empty error body
  }

  return { hasStructuredBody, code, message, requestId };
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'DELETE';
  body?: unknown;
  idempotencyKey?: string;
  producerPhase?: string;
  signal?: AbortSignal;
}

export async function apiFetch<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const method = opts.method ?? 'GET';
  const headers: Record<string, string> = {
    Accept: 'application/json',
  };

  if (opts.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET' && inMemoryCsrfToken) {
    headers['X-CSRF-Token'] = inMemoryCsrfToken;
  }
  if (opts.idempotencyKey) {
    headers['Idempotency-Key'] = opts.idempotencyKey;
  }

  let res: Response;
  try {
    res = await fetch(path, {
      method,
      credentials: 'include',
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
    });
  } catch {
    throw new BackendNotImplementedError(
      `FastAPI backend unreachable for ${path} (${opts.producerPhase ?? 'Phase 6 API'})`,
      opts.producerPhase ?? 'Phase 6',
    );
  }

  if (res.status === 404 || res.status === 501 || res.status === 502) {
    throw new BackendNotImplementedError(
      `Endpoint ${path} not yet implemented (${opts.producerPhase ?? 'Phase 6'})`,
      opts.producerPhase ?? 'Phase 6',
    );
  }

  if (res.status === 503) {
    const parsed = await parseApiErrorPayload(res);
    if (parsed.hasStructuredBody) {
      throw new HttpApiError(res.status, parsed.code, parsed.message, parsed.requestId);
    }
    throw new BackendNotImplementedError(
      `Endpoint ${path} not yet implemented (${opts.producerPhase ?? 'Phase 6'})`,
      opts.producerPhase ?? 'Phase 6',
    );
  }

  if (!res.ok) {
    const parsed = await parseApiErrorPayload(res);
    throw new HttpApiError(res.status, parsed.code, parsed.message, parsed.requestId);
  }

  return (await res.json()) as T;
}
