const BASE = import.meta.env.VITE_API_BASE_URL || ''

async function request(path, options = {}) {
  const url = `${BASE}${path}`
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  const text = await res.text()
  let data = {}
  try {
    data = text ? JSON.parse(text) : {}
  } catch {
    data = { raw: text }
  }
  if (!res.ok) {
    const msg = data?.error?.message || data?.detail || `Request failed (${res.status})`
    throw new Error(msg)
  }
  return data
}

export const api = {
  getHealth: () => request('/api/health'),
  getOverview: () => request('/api/dashboard/overview'),
  ingestAlert: (payload) =>
    request('/api/alerts/ingest', { method: 'POST', body: JSON.stringify(payload) }),
  simulateAlert: ({ alertNumber = null, hero = false } = {}) =>
    request('/api/alerts/simulate', {
      method: 'POST',
      body: JSON.stringify({ alert_number: alertNumber, hero }),
    }),
  getIncident: (incidentId) => request(`/api/incidents/${incidentId}`),
  rerunComparison: (incidentId) =>
    request(`/api/incidents/${incidentId}/compare`, { method: 'POST' }),
  submitFeedback: (incidentId, payload) =>
    request(`/api/incidents/${incidentId}/feedback`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  resolveIncident: (incidentId, payload) =>
    request(`/api/incidents/${incidentId}/resolve`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getLearnedMemory: () => request('/api/memory/learned'),
  refreshMemory: () => request('/api/memory/refresh', { method: 'POST' }),
  getLearningCurveReplay: () => request('/api/learning-curve/replay'),
}
