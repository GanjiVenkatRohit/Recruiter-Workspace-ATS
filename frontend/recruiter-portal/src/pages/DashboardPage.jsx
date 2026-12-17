import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { dashboardApi } from '../services/dashboardApi';

export default function DashboardPage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: dashboardApi.getSummary,
  });

  if (isLoading) {
    return <div className="text-sm text-slate-600">Loading workspace overview...</div>;
  }

  if (isError) {
    return (
      <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
        {error?.message || 'Failed to load dashboard summary.'}
      </div>
    );
  }

  const stats = [
    { label: 'Active Jobs', value: data.active_jobs },
    { label: 'Total Applications', value: data.total_applications },
    { label: 'Portal Applications', value: data.portal_applications },
    { label: 'Manual Uploads', value: data.manual_uploads },
    { label: 'Shortlisted', value: data.shortlisted_candidates },
    { label: 'Needs Review', value: data.needs_review_candidates },
    { label: 'Not Matched', value: data.not_matched_candidates ?? 0 },
  ];

  const recentActivities = data.recent_activities || [];

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome, {data.recruiter_name}
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Workspace: <span className="font-medium text-slate-800">{data.workspace_name}</span>
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to="/jobs/new"
            className="px-3.5 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Create Job
          </Link>
          <Link
            to="/upload"
            className="px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Upload Resumes
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm"
          >
            <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
              {stat.label}
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-2">{stat.value}</div>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">Recent Recruiter Activities</h2>
          <Link to="/applications" className="text-xs font-medium text-indigo-600 hover:underline">
            View Applications
          </Link>
        </div>

        {recentActivities.length === 0 ? (
          <p className="text-sm text-slate-500">No workspace activity recorded yet.</p>
        ) : (
          <div className="divide-y divide-slate-200">
            {recentActivities.map((item) => (
              <div key={item.id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 text-sm">
                <div>
                  <span className="font-medium text-slate-900">{item.summary}</span>
                  <div className="text-xs text-slate-500">
                    {item.actor_name} &bull; <code>{item.action}</code>
                  </div>
                </div>
                <span className="text-xs text-slate-400 shrink-0">
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
