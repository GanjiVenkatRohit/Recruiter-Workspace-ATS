import { create } from 'zustand';

// Stores non-sensitive UI state only; auth tokens remain strictly in HTTP-only cookies.
export const useAuthStore = create((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  clearUser: () => set({ user: null }),
}));
