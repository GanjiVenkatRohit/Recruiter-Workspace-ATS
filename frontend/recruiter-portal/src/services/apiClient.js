const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

let refreshInFlight = null;

function formatApiError(data, fallbackMessage) {
  if (!data) return fallbackMessage;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg || String(item)).join(', ');
  }
  return fallbackMessage;
}

async function tryRefreshSession() {
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    })
      .then((res) => res.ok)
      .catch(() => false)
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

export async function apiRequest(path, options = {}) {
  const { retryOnUnauthorized = true, headers = {}, ...rest } = options;

  const isFormData = rest.body instanceof FormData;
  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    credentials: 'include',
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...headers,
    },
  });

  if (response.status === 401 && retryOnUnauthorized && !path.startsWith('/auth/login') && !path.startsWith('/auth/register') && !path.startsWith('/auth/refresh')) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      return apiRequest(path, { ...options, retryOnUnauthorized: false });
    }
  }

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await response.json();
  }

  if (!response.ok) {
    const error = new Error(formatApiError(data, `Request failed (${response.status})`));
    error.status = response.status;
    error.code = data?.code;
    throw error;
  }

  return data;
}
