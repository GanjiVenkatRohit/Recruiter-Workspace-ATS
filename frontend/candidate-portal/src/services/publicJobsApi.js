import { publicApiRequest } from './apiClient';

export const publicJobsApi = {
  list({ search = '', department = '', location = '', employmentType = '', page = 1, pageSize = 20 } = {}) {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (department) params.set('department', department);
    if (location) params.set('location', location);
    if (employmentType) params.set('employment_type', employmentType);
    params.set('page', String(page));
    params.set('page_size', String(pageSize));
    return publicApiRequest(`/public/jobs?${params.toString()}`, { method: 'GET' });
  },

  get(jobId) {
    return publicApiRequest(`/public/jobs/${jobId}`, { method: 'GET' });
  },
};
