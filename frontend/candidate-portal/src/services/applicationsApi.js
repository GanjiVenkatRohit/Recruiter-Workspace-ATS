import { publicApiRequest } from './apiClient';

export const applicationsApi = {
  parseResume(file, jobId) {
    const formData = new FormData();
    formData.append('file', file);
    if (jobId) {
      formData.append('job_id', jobId);
    }
    return publicApiRequest('/public/resumes/parse', {
      method: 'POST',
      body: formData,
    });
  },

  submitApplication(jobId, payload) {
    return publicApiRequest(`/public/jobs/${jobId}/applications`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};
