import { apiRequest } from './apiClient';

export const authApi = {
  register(payload) {
    return apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  login(payload) {
    return apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  logout() {
    return apiRequest('/auth/logout', {
      method: 'POST',
      retryOnUnauthorized: false,
    });
  },

  me() {
    return apiRequest('/auth/me', {
      method: 'GET',
    });
  },
};
