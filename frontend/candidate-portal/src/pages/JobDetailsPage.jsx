import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Briefcase, Building2, Clock, MapPin } from 'lucide-react';
import { publicJobsApi } from '../services/publicJobsApi';
import FormattedJobDescription from '../components/jobs/FormattedJobDescription';

const EMPLOYMENT_LABELS = {
  full_time: 'Full-time',
  part_time: 'Part-time',
  contract: 'Contract',
  internship: 'Internship',
};

function formatExperience(minYears, maxYears) {
  if (minYears == null && maxYears == null) return 'Any experience';
  if (minYears != null && maxYears != null) return `${minYears}–${maxYears} years`;
  if (minYears != null) return `${minYears}+ years`;
  return `Up to ${maxYears} years`;
}

export default function JobDetailsPage() {
  const { jobId } = useParams();

  const { data: job, isLoading, isError, error } = useQuery({
    queryKey: ['public', 'jobs', jobId],
    queryFn: () => publicJobsApi.get(jobId),
  });

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <Briefcase className="w-5 h-5 text-indigo-600" />
            <span className="text-lg font-semibold text-slate-900">Careers Portal</span>
          </Link>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-10 space-y-6">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to All Positions</span>
        </Link>

        {isLoading ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
            Loading job details...
          </div>
        ) : isError || !job ? (
          <div className="bg-white rounded-xl border border-rose-200 p-6 text-sm text-rose-700">
            {error?.message || 'This job is not available or is no longer accepting applications.'}
          </div>
        ) : (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">{job.title}</h1>
                <div className="flex flex-wrap items-center gap-4 text-sm text-slate-500 mt-2">
                  <span className="inline-flex items-center gap-1.5">
                    <Building2 className="w-4 h-4" />
                    {job.organization_name}
                    {job.department ? ` · ${job.department}` : ''}
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <MapPin className="w-4 h-4" />
                    {job.location || 'Remote / Flexible'}
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <Clock className="w-4 h-4" />
                    {EMPLOYMENT_LABELS[job.employment_type] || job.employment_type} &bull;{' '}
                    {formatExperience(job.min_experience_years, job.max_experience_years)}
                  </span>
                </div>
              </div>

              <Link
                to={`/jobs/${job.id}/apply`}
                className="px-5 py-2.5 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 shrink-0 text-center"
              >
                Apply Now
              </Link>
            </div>

            <div className="pt-6 border-t border-slate-200">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 mb-3">
                About the Role
              </h2>
              <FormattedJobDescription description={job.description} />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
