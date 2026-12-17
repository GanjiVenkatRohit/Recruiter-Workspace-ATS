import { apiRequest } from './apiClient';

export const dashboardApi = {
  getSummary() {
    return apiRequest('/dashboard/summary', {
      method: 'GET',
    });
  },
};
