import { API_BASE } from './config';

const DEFAULT_TIMEOUT_MS = 8000;

/**
 * @typedef {{ ok: boolean, data: any, error: string | null, status: number }} ApiResult
 */

async function parseBody(res) {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function errorMessage(data, status) {
  if (data == null) return `Request failed (${status})`;
  if (typeof data === 'string') return data;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map((d) => d.msg || String(d)).join('; ');
  }
  return `Request failed (${status})`;
}

/**
 * Low-level JSON request. Never logs request bodies (API keys stay out of console).
 */
export async function apiRequest(method, path, body, options = {}) {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, headers = {} } = options;
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(url, {
      method,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...headers,
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

    const data = await parseBody(res);

    if (!res.ok) {
      return {
        ok: false,
        data: null,
        error: errorMessage(data, res.status),
        status: res.status,
      };
    }

    return { ok: true, data, error: null, status: res.status };
  } catch (err) {
    const msg =
      err?.name === 'AbortError'
        ? 'Request timed out — is the backend running?'
        : 'Cannot reach backend — start api_server on 127.0.0.1:8787';
    return { ok: false, data: null, error: msg, status: 0 };
  } finally {
    clearTimeout(timer);
  }
}

export function apiGet(path, options) {
  return apiRequest('GET', path, undefined, options);
}

export function apiPost(path, body, options) {
  return apiRequest('POST', path, body, options);
}

export function apiDelete(path, options) {
  return apiRequest('DELETE', path, undefined, options);
}

/** Back-compat: returns parsed JSON or null. */
export async function apiFetch(path, options = {}) {
  const method = options.method || 'GET';
  let body;
  if (options.body) {
    try {
      body = JSON.parse(options.body);
    } catch {
      body = options.body;
    }
  }
  const result = await apiRequest(method, path, body, options);
  return result.ok ? result.data : null;
}

export async function checkApiHealth() {
  const result = await apiGet('/health', { timeoutMs: 2500 });
  return result.ok && result.data?.ok === true;
}
