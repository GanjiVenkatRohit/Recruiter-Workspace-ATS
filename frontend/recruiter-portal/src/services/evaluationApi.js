import { apiRequest } from './apiClient';

export const evaluationApi = {
  getJobRules(jobId) {
    return apiRequest(`/jobs/${jobId}/rules`, { method: 'GET' });
  },

  saveJobRules(jobId, payload) {
    return apiRequest(`/jobs/${jobId}/rules`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  listJobRuleVersions(jobId) {
    return apiRequest(`/jobs/${jobId}/rules/versions`, { method: 'GET' });
  },

  runJobEvaluations(jobId) {
    return apiRequest(`/jobs/${jobId}/evaluations/run`, { method: 'POST' });
  },

  listJobEvaluations(jobId) {
    return apiRequest(`/jobs/${jobId}/evaluations`, { method: 'GET' });
  },

  evaluateApplication(applicationId) {
    return apiRequest(`/applications/${applicationId}/evaluate`, { method: 'POST' });
  },

  overrideEvaluation(applicationId, payload) {
    return apiRequest(`/applications/${applicationId}/evaluations/override`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};
