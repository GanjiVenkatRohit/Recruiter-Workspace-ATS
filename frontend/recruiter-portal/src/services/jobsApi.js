import { apiRequest } from './apiClient';

export const jobsApi = {
  list({ status = '', search = '', page = 1, pageSize = 20 } = {}) {
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    if (search) params.set('search', search);
    params.set('page', String(page));
    params.set('page_size', String(pageSize));
    return apiRequest(`/jobs?${params.toString()}`, { method: 'GET' });
  },

  get(jobId) {
    return apiRequest(`/jobs/${jobId}`, { method: 'GET' });
  },

  create(payload) {
    return apiRequest('/jobs', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  update(jobId, payload) {
    return apiRequest(`/jobs/${jobId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  publish(jobId) {
    return apiRequest(`/jobs/${jobId}/publish`, { method: 'POST' });
  },

  close(jobId) {
    return apiRequest(`/jobs/${jobId}/close`, { method: 'POST' });
  },

  archive(jobId) {
    return apiRequest(`/jobs/${jobId}/archive`, { method: 'POST' });
  },

  analytics(jobId) {
    return apiRequest(`/jobs/${jobId}/analytics`, { method: 'GET' });
  },
};
