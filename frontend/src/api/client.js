const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

function getToken() {
  return localStorage.getItem('allerscan_token');
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const message = data?.detail || `Error HTTP ${res.status}`;
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),
  register: (alias, password) =>
    request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ alias, password }),
    }),
  login: (alias, password) =>
    request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ alias, password }),
    }),
  getCatalog: () => request('/api/profile/allergens-catalog'),
  getProfile: () => request('/api/profile'),
  updateProfile: (payload) =>
    request('/api/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  analyzeScan: (file, productLabel = '') => {
    const form = new FormData();
    form.append('image', file);
    if (productLabel.trim()) {
      form.append('product_label', productLabel.trim());
    }
    return request('/api/scans/analyze', {
      method: 'POST',
      body: form,
    });
  },
  getHistory: (limit = 30) => request(`/api/scans/history?limit=${limit}`),
  reportError: (scanId, payload) =>
    request(`/api/scans/${scanId}/feedback`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getEvaluationSummary: () => request('/api/evaluation/summary'),
};
