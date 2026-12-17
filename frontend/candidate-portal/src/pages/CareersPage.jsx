import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Briefcase, Building2, Clock, MapPin, Search } from 'lucide-react';
import { publicJobsApi } from '../services/publicJobsApi';

const EMPLOYMENT_LABELS = {
  full_time: 'Full-time',
  part_time: 'Part-time',
  contract: 'Contract',
  internship: 'Internship',
};

function formatExperience(minYears, maxYears) {
  if (minYears == null && maxYears == null) return 'Any experience';
  if (minYears != null && maxYears != null) return `${minYears}–${maxYears} yrs`;
  if (minYears != null) return `${minYears}+ yrs`;
  return `Up to ${maxYears} yrs`;
}

export default function CareersPage() {
  const [filters, setFilters] = useState({
    search: '',
    department: '',
    location: '',
    employmentType: '',
  });
  const [appliedFilters, setAppliedFilters] = useState(filters);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['public', 'jobs', appliedFilters],
    queryFn: () => publicJobsApi.list(appliedFilters),
  });

  const handleSubmit = (event) => {
    event.preventDefault();
    setAppliedFilters({
      search: filters.search.trim(),
      department: filters.department.trim(),
      location: filters.location.trim(),
      employmentType: filters.employmentType,
    });
  };

  const handleReset = () => {
    const empty = { search: '', department: '', location: '', employmentType: '' };
    setFilters(empty);
    setAppliedFilters(empty);
  };

  const jobs = data?.items || [];

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <Briefcase className="w-5 h-5 text-indigo-600" />
            <span className="text-lg font-semibold text-slate-900">Careers Portal</span>
          </Link>
          <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700">
            Open Positions
          </span>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-10 space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Explore Open Roles</h1>
          <p className="text-sm text-slate-600 mt-1">
            Browse published positions. No account is required to view jobs or apply.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm grid grid-cols-1 md:grid-cols-5 gap-3"
        >
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={filters.search}
              onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
              placeholder="Search title or keywords..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <input
            type="text"
            value={filters.department}
            onChange={(e) => setFilters((p) => ({ ...p, department: e.target.value }))}
            placeholder="Department"
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />

          <input
            type="text"
            value={filters.location}
            onChange={(e) => setFilters((p) => ({ ...p, location: e.target.value }))}
            placeholder="Location"
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />

          <div className="flex gap-2">
            <select
              value={filters.employmentType}
              onChange={(e) => setFilters((p) => ({ ...p, employmentType: e.target.value }))}
              className="flex-1 px-2.5 py-2 rounded-lg border border-slate-300 text-sm bg-white focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            >
              <option value="">All types</option>
              <option value="full_time">Full-time</option>
              <option value="part_time">Part-time</option>
              <option value="contract">Contract</option>
              <option value="internship">Internship</option>
            </select>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Filter
            </button>
          </div>
        </form>

        {isLoading ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
            Loading open positions...
          </div>
        ) : isError ? (
          <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
            {error?.message || 'Unable to load published jobs.'}
          </div>
        ) : jobs.length === 0 ? (
          <div className="bg-white rounded-xl border border-slate-200 p-10 text-center space-y-3">
            <p className="text-base font-semibold text-slate-900">No open positions match right now</p>
            <p className="text-sm text-slate-500">
              Try clearing your search filters or check back soon for newly published jobs.
            </p>
            {(appliedFilters.search ||
              appliedFilters.department ||
              appliedFilters.location ||
              appliedFilters.employmentType) && (
              <button
                type="button"
                onClick={handleReset}
                className="px-4 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Clear filters
              </button>
            )}
          </div>
        ) : (
          <div className="space-y-3">
            {jobs.map((job) => (
              <Link
                key={job.id}
                to={`/jobs/${job.id}`}
                className="block bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:border-indigo-300 hover:shadow transition-all"
              >
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">{job.title}</h2>
                    <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 mt-1.5">
                      <span className="inline-flex items-center gap-1">
                        <Building2 className="w-3.5 h-3.5" />
                        {job.organization_name}
                        {job.department ? ` · ${job.department}` : ''}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="w-3.5 h-3.5" />
                        {job.location || 'Remote / Flexible'}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" />
                        {EMPLOYMENT_LABELS[job.employment_type] || job.employment_type} &bull;{' '}
                        {formatExperience(job.min_experience_years, job.max_experience_years)}
                      </span>
                    </div>
                  </div>

                  <span className="inline-flex items-center justify-center px-3.5 py-2 rounded-lg bg-indigo-50 text-indigo-700 text-sm font-medium shrink-0">
                    View Details
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
