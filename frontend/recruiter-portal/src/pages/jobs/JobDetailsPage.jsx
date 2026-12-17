import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Pencil } from 'lucide-react';
import { jobsApi } from '../../services/jobsApi';
import JobStatusBadge, {
  formatEmploymentType,
  formatExperienceRange,
} from '../../components/jobs/JobStatusBadge';
import JobEvaluationSection from '../../components/evaluation/JobEvaluationSection';
import FormattedJobDescription from '../../components/jobs/FormattedJobDescription';

export default function JobDetailsPage() {
  const { jobId } = useParams();
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState('');

  const { data: job, isLoading, isError, error } = useQuery({
    queryKey: ['jobs', jobId],
    queryFn: () => jobsApi.get(jobId),
  });

  const { data: analytics } = useQuery({
    queryKey: ['jobs', jobId, 'analytics'],
    queryFn: () => jobsApi.analytics(jobId),
    enabled: Boolean(job),
  });

  const transitionMutation = useMutation({
    mutationFn: (action) => jobsApi[action](jobId),
    onSuccess: () => {
      setActionError('');
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err) => {
      setActionError(err.message || 'Unable to update job status.');
    },
  });

  if (isLoading) {
    return <div className="text-sm text-slate-600">Loading job details...</div>;
  }

  if (isError || !job) {
    return (
      <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
        {error?.message || 'Job not found.'}
      </div>
    );
  }

  return (
    <div className="max-w-4xl space-y-6">
      <Link
        to="/jobs"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="w-4 h-4" />
        <span>Back to Jobs</span>
      </Link>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900">{job.title}</h1>
              <JobStatusBadge status={job.status} />
            </div>
            <p className="text-sm text-slate-600 mt-1">
              {job.department || 'General'} &bull; {job.location || 'Unspecified location'} &bull;{' '}
              {formatEmploymentType(job.employment_type)}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {job.status !== 'archived' && (
              <Link
                to={`/jobs/${job.id}/edit`}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <Pencil className="w-4 h-4" />
                <span>Edit</span>
              </Link>
            )}
            {(job.status === 'draft' || job.status === 'closed') && (
              <button
                type="button"
                disabled={transitionMutation.isPending}
                onClick={() => transitionMutation.mutate('publish')}
                className="px-3.5 py-2 rounded-lg bg-emerald-600 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                Publish Job
              </button>
            )}
            {job.status === 'published' && (
              <button
                type="button"
                disabled={transitionMutation.isPending}
                onClick={() => transitionMutation.mutate('close')}
                className="px-3.5 py-2 rounded-lg bg-amber-600 text-sm font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
              >
                Close Job
              </button>
            )}
            {job.status !== 'archived' && (
              <button
                type="button"
                disabled={transitionMutation.isPending}
                onClick={() => transitionMutation.mutate('archive')}
                className="px-3.5 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Archive
              </button>
            )}
          </div>
        </div>

        {actionError && (
          <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
            {actionError}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-slate-200 text-sm">
          <div>
            <div className="text-xs font-medium uppercase text-slate-400">Experience Range</div>
            <div className="font-medium text-slate-800 mt-1">
              {formatExperienceRange(job.min_experience_years, job.max_experience_years)}
            </div>
          </div>
          <div>
            <div className="text-xs font-medium uppercase text-slate-400">Published At</div>
            <div className="font-medium text-slate-800 mt-1">
              {job.published_at ? new Date(job.published_at).toLocaleString() : 'Not published'}
            </div>
          </div>
          <div>
            <div className="text-xs font-medium uppercase text-slate-400">Last Updated</div>
            <div className="font-medium text-slate-800 mt-1">
              {new Date(job.updated_at).toLocaleString()}
            </div>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-200">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 mb-2">
            Description
          </h2>
          <FormattedJobDescription description={job.description} />
        </div>
      </div>

      {analytics && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
          <h2 className="text-base font-semibold text-slate-900">Job Application Analytics</h2>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-sm">
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
              <div className="text-xs text-slate-500">Total</div>
              <div className="text-xl font-bold text-slate-900">{analytics.total_applications}</div>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
              <div className="text-xs text-slate-500">Portal</div>
              <div className="text-xl font-bold text-slate-900">{analytics.portal_applications}</div>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
              <div className="text-xs text-slate-500">Manual</div>
              <div className="text-xl font-bold text-slate-900">{analytics.manual_uploads}</div>
            </div>
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3">
              <div className="text-xs text-emerald-700">Shortlisted</div>
              <div className="text-xl font-bold text-emerald-900">
                {analytics.by_evaluation_category?.shortlisted ?? 0}
              </div>
            </div>
            <div className="rounded-lg bg-amber-50 border border-amber-200 p-3">
              <div className="text-xs text-amber-700">Needs Review</div>
              <div className="text-xl font-bold text-amber-900">
                {analytics.by_evaluation_category?.needs_review ?? 0}
              </div>
            </div>
          </div>
        </div>
      )}

      <JobEvaluationSection jobId={job.id} />
    </div>
  );
}
