import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Briefcase, FileText, LayoutDashboard, LogOut, Upload, Users } from 'lucide-react';
import { authApi } from '../../services/authApi';
import { useAuthStore } from '../../stores/authStore';

const NAV_ITEMS = [
  { label: 'Dashboard', to: '/dashboard', icon: LayoutDashboard, enabled: true },
  { label: 'Jobs', to: '/jobs', icon: Briefcase, enabled: true },
  { label: 'Manual Upload', to: '/upload', icon: Upload, enabled: true },
  { label: 'Candidates', to: '/candidates', icon: Users, enabled: true },
  { label: 'Applications', to: '/applications', icon: FileText, enabled: true },
];

export default function DashboardLayout() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);
  const clearUser = useAuthStore((state) => state.clearUser);

  const logoutMutation = useMutation({
    mutationFn: authApi.logout,
    onSettled: () => {
      clearUser();
      queryClient.removeQueries({ queryKey: ['auth'] });
      queryClient.clear();
      navigate('/login', { replace: true });
    },
  });

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 bg-slate-900 text-slate-100 flex flex-col">
        <div className="px-6 py-5 border-b border-slate-800">
          <div className="text-lg font-semibold tracking-tight text-white">
            Recruiter Workspace
          </div>
          <div className="text-xs text-slate-400 mt-0.5 truncate">
            {user?.organization?.name || 'ATS Workspace'}
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ label, to, icon: Icon, enabled }) =>
            enabled ? (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                <span>{label}</span>
              </NavLink>
            ) : (
              <div
                key={to}
                className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-500 cursor-not-allowed"
                title="Scheduled for an upcoming build phase"
              >
                <Icon className="w-4 h-4" />
                <span>{label}</span>
              </div>
            )
          )}
        </nav>

        <div className="p-4 border-t border-slate-800">
          <div className="text-sm font-medium text-white truncate">{user?.full_name}</div>
          <div className="text-xs text-slate-400 truncate mb-3">{user?.email}</div>
          <button
            type="button"
            onClick={() => logoutMutation.mutate()}
            disabled={logoutMutation.isPending}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 transition-colors disabled:opacity-50"
          >
            <LogOut className="w-4 h-4" />
            <span>{logoutMutation.isPending ? 'Signing out...' : 'Sign out'}</span>
          </button>
        </div>
      </aside>

      <main className="flex-1 p-8 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}
