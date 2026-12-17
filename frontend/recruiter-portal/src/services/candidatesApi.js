import { apiRequest } from './apiClient';

export const candidatesApi = {
  list({ search = '', skill = '', sortBy = 'updated_at', page = 1, pageSize = 20 } = {}) {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (skill) params.set('skill', skill);
    if (sortBy) params.set('sort_by', sortBy);
    params.set('page', String(page));
    params.set('page_size', String(pageSize));
    return apiRequest(`/candidates?${params.toString()}`, { method: 'GET' });
  },

  get(candidateId) {
    return apiRequest(`/candidates/${candidateId}`, { method: 'GET' });
  },

  update(candidateId, payload) {
    return apiRequest(`/candidates/${candidateId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },
};
