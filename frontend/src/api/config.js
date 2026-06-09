/** Host (no path). Default: local api_server on 8787. */
export const API_HOST = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8787').replace(/\/$/, '');

/** All REST routes are under /api (see api_server.py). */
export const API_BASE = API_HOST.endsWith('/api') ? API_HOST : `${API_HOST}/api`;

export const HEALTH_URL = `${API_BASE}/health`;
