import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Search } from 'lucide-react';
import { jobsApi } from '../../services/jobsApi';
import JobStatusBadge, {
  formatEmploymentType,
  formatExperienceRange,
} from '../../components/jobs/JobStatusBadge';

const STATUS_TABS = [
  { label: 'All', value: '' },
  { label: 'Published', value: 'published' },
  { label: 'Draft', value: 'draft' },
  { label: 'Closed', value: 'closed' },
  { label: 'Archived', value: 'archived' },
];

export default function JobsPage() {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [actionError, setActionError] = useState('');

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['jobs', { statusFilter, search }],
    queryFn: () => jobsApi.list({ status: statusFilter, search }),
  });

  const invalidateJobs = () => {
    queryClient.invalidateQueries({ queryKey: ['jobs'] });
    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
  };

  const transitionMutation = useMutation({
    mutationFn: ({ action, jobId }) => jobsApi[action](jobId),
    onSuccess: () => {
      setActionError('');
      invalidateJobs();
    },
    onError: (err) => {
      setActionError(err.message || 'Failed to update job status.');
    },
  });

  const handleSearchSubmit = (event) => {
    event.preventDefault();
    setSearch(searchInput.trim());
  };

  const jobs = data?.items || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Jobs</h1>
          <p className="text-sm text-slate-600 mt-1">
            Create, publish, close, and manage open positions for your careers portal.
          </p>
        </div>

        <Link
          to="/jobs/new"
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>Create Job</span>
        </Link>
      </div>

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white rounded-xl border border-slate-200 p-4">
        <div className="flex flex-wrap gap-1.5">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || 'all'}
              type="button"
              onClick={() => setStatusFilter(tab.value)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                statusFilter === tab.value
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search title, dept, location..."
              className="pl-9 pr-3 py-1.5 w-64 rounded-lg border border-slate-300 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
          <button
            type="submit"
            className="px-3 py-1.5 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Search
          </button>
        </form>
      </div>

      {actionError && (
        <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
          {actionError}
        </div>
      )}

      {isLoading ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
          Loading jobs...
        </div>
      ) : isError ? (
        <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error?.message || 'Failed to load jobs.'}
        </div>
      ) : jobs.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center">
          <p className="text-sm font-medium text-slate-800">No jobs found</p>
          <p className="text-sm text-slate-500 mt-1">
            Create your first job opening and publish it to make it visible on the public careers
            page.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Job Title</th>
                <th className="py-3 px-4">Department / Location</th>
                <th className="py-3 px-4">Type &amp; Experience</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-sm">
              {jobs.map((job) => (
                <tr key={job.id} className="hover:bg-slate-50">
                  <td className="py-3.5 px-4">
                    <Link
                      to={`/jobs/${job.id}`}
                      className="font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {job.title}
                    </Link>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    <div>{job.department || 'General'}</div>
                    <div className="text-xs text-slate-400">{job.location || 'Unspecified'}</div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    <div>{formatEmploymentType(job.employment_type)}</div>
                    <div className="text-xs text-slate-400">
                      {formatExperienceRange(job.min_experience_years, job.max_experience_years)}
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <JobStatusBadge status={job.status} />
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="flex items-center justify-end gap-2">
                      {job.status !== 'archived' && (
                        <Link
                          to={`/jobs/${job.id}/edit`}
                          className="px-2.5 py-1 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          Edit
                        </Link>
                      )}
                      {(job.status === 'draft' || job.status === 'closed') && (
                        <button
                          type="button"
                          disabled={transitionMutation.isPending}
                          onClick={() =>
                            transitionMutation.mutate({ action: 'publish', jobId: job.id })
                          }
                          className="px-2.5 py-1 rounded bg-emerald-600 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                        >
                          Publish
                        </button>
                      )}
                      {job.status === 'published' && (
                        <button
                          type="button"
                          disabled={transitionMutation.isPending}
                          onClick={() =>
                            transitionMutation.mutate({ action: 'close', jobId: job.id })
                          }
                          className="px-2.5 py-1 rounded bg-amber-600 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
                        >
                          Close
                        </button>
                      )}
                      {job.status !== 'archived' && (
                        <button
                          type="button"
                          disabled={transitionMutation.isPending}
                          onClick={() =>
                            transitionMutation.mutate({ action: 'archive', jobId: job.id })
                          }
                          className="px-2.5 py-1 rounded border border-slate-300 text-xs font-medium text-slate-600 hover:bg-slate-100 disabled:opacity-50"
                        >
                          Archive
                        </button>
                      )}
                    </div>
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
