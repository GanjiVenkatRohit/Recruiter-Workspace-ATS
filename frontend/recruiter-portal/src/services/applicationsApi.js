import { apiRequest } from './apiClient';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const applicationsApi = {
  parseManualResume(file, jobId) {
    const formData = new FormData();
    formData.append('file', file);
    if (jobId) {
      formData.append('job_id', jobId);
    }
    return apiRequest('/resumes/parse', {
      method: 'POST',
      body: formData,
    });
  },

  createManualApplication(payload) {
    return apiRequest('/applications/manual', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  bulkUploadResumes(jobId, files) {
    const formData = new FormData();
    for (const file of files) {
      formData.append('files', file);
    }
    return apiRequest(`/jobs/${jobId}/resumes`, {
      method: 'POST',
      body: formData,
    });
  },

  list({ jobId = '', source = '', status = '', search = '', page = 1, pageSize = 20 } = {}) {
    const params = new URLSearchParams();
    if (jobId) params.set('job_id', jobId);
    if (source) params.set('source', source);
    if (status) params.set('status', status);
    if (search) params.set('search', search);
    params.set('page', String(page));
    params.set('page_size', String(pageSize));
    return apiRequest(`/applications?${params.toString()}`, { method: 'GET' });
  },

  get(applicationId) {
    return apiRequest(`/applications/${applicationId}`, { method: 'GET' });
  },

  updateStatus(applicationId, status) {
    return apiRequest(`/applications/${applicationId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  },

  addNote(applicationId, content) {
    return apiRequest(`/applications/${applicationId}/notes`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    });
  },

  getResumeDownloadUrl(resumeId) {
    return `${API_BASE}/resumes/${resumeId}/download`;
  },
};
