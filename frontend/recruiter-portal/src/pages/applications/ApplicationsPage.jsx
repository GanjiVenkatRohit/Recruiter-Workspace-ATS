import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search } from 'lucide-react';
import { applicationsApi } from '../../services/applicationsApi';
import { jobsApi } from '../../services/jobsApi';
import {
  APPLICATION_STATUSES,
  EvaluationCategoryBadge,
  formatAppStatus,
} from '../../components/evaluation/EvaluationBadge';

export default function ApplicationsPage() {
  const [filters, setFilters] = useState({
    jobId: '',
    source: '',
    status: '',
    search: '',
  });
  const [applied, setApplied] = useState(filters);

  const { data: jobsData } = useQuery({
    queryKey: ['jobs', { pageSize: 100 }],
    queryFn: () => jobsApi.list({ pageSize: 100 }),
  });

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['applications', applied],
    queryFn: () => applicationsApi.list(applied),
  });

  const handleSubmit = (event) => {
    event.preventDefault();
    setApplied({ ...filters, search: filters.search.trim() });
  };

  const applications = data?.items || [];
  const jobs = jobsData?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Applications</h1>
        <p className="text-sm text-slate-600 mt-1">
          Review applications from the public careers portal and manual recruiter uploads.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl border border-slate-200 p-4 grid grid-cols-1 md:grid-cols-5 gap-3"
      >
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
            placeholder="Candidate or job..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </div>

        <select
          value={filters.jobId}
          onChange={(e) => setFilters((p) => ({ ...p, jobId: e.target.value }))}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Jobs</option>
          {jobs.map((job) => (
            <option key={job.id} value={job.id}>
              {job.title}
            </option>
          ))}
        </select>

        <select
          value={filters.source}
          onChange={(e) => setFilters((p) => ({ ...p, source: e.target.value }))}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Sources</option>
          <option value="candidate_portal">Candidate Portal</option>
          <option value="recruiter_upload">Recruiter Upload</option>
        </select>

        <select
          value={filters.status}
          onChange={(e) => setFilters((p) => ({ ...p, status: e.target.value }))}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Stages</option>
          {APPLICATION_STATUSES.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>

        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Filter
        </button>
      </form>

      {isLoading ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
          Loading applications...
        </div>
      ) : isError ? (
        <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error?.message || 'Failed to load applications.'}
        </div>
      ) : applications.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-sm text-slate-600">
          No applications match your filters yet.
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Candidate</th>
                <th className="py-3 px-4">Job</th>
                <th className="py-3 px-4">Source</th>
                <th className="py-3 px-4">Stage</th>
                <th className="py-3 px-4">Evaluation</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {applications.map((app) => (
                <tr key={app.id} className="hover:bg-slate-50">
                  <td className="py-3.5 px-4">
                    <Link
                      to={`/applications/${app.id}`}
                      className="font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {app.candidate?.full_name}
                    </Link>
                    <div className="text-xs text-slate-500">{app.candidate?.email}</div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-700">
                    <Link to={`/jobs/${app.job_id}`} className="hover:text-indigo-600">
                      {app.job_title}
                    </Link>
                  </td>
                  <td className="py-3.5 px-4">
                    <code className="text-xs bg-slate-100 px-2 py-0.5 rounded text-slate-700">
                      {app.source}
                    </code>
                  </td>
                  <td className="py-3.5 px-4 text-slate-700">{formatAppStatus(app.status)}</td>
                  <td className="py-3.5 px-4">
                    {app.latest_evaluation ? (
                      <div className="flex items-center gap-2">
                        <EvaluationCategoryBadge
                          category={app.latest_evaluation.effective_category}
                        />
                        <span className="text-xs font-semibold text-slate-700">
                          {app.latest_evaluation.overall_score}%
                        </span>
                      </div>
                    ) : (
                      <span className="text-xs text-slate-400">Not evaluated</span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Link
                      to={`/applications/${app.id}`}
                      className="px-3 py-1.5 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      Review
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
