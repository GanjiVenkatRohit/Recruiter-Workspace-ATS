import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search } from 'lucide-react';
import { candidatesApi } from '../../services/candidatesApi';

export default function CandidatesPage() {
  const [filters, setFilters] = useState({ search: '', skill: '', sortBy: 'updated_at' });
  const [applied, setApplied] = useState(filters);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['candidates', applied],
    queryFn: () => candidatesApi.list(applied),
  });

  const handleSubmit = (event) => {
    event.preventDefault();
    setApplied({
      search: filters.search.trim(),
      skill: filters.skill.trim(),
      sortBy: filters.sortBy,
    });
  };

  const candidates = data?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Candidates</h1>
        <p className="text-sm text-slate-600 mt-1">
          Centralized candidate profiles across portal applications and recruiter manual uploads.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl border border-slate-200 p-4 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
            placeholder="Search name, email, location..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </div>

        <input
          type="text"
          value={filters.skill}
          onChange={(e) => setFilters((p) => ({ ...p, skill: e.target.value }))}
          placeholder="Filter by skill (e.g. Python)"
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm"
        />

        <select
          value={filters.sortBy}
          onChange={(e) => {
            const sortBy = e.target.value;
            setFilters((p) => ({ ...p, sortBy }));
            setApplied((p) => ({ ...p, sortBy }));
          }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="updated_at">Sort: Recently Updated</option>
          <option value="name">Sort: Name (A–Z)</option>
          <option value="experience">Sort: Experience (High–Low)</option>
        </select>

        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Apply Filters
        </button>
      </form>

      {isLoading ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
          Loading candidates...
        </div>
      ) : isError ? (
        <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
          {error?.message || 'Failed to load candidates.'}
        </div>
      ) : candidates.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-sm text-slate-600">
          No candidates found yet. Candidates appear once submitted via the Careers Portal or
          Manual Upload.
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Candidate</th>
                <th className="py-3 px-4">Location &amp; Phone</th>
                <th className="py-3 px-4">Experience</th>
                <th className="py-3 px-4">Skills</th>
                <th className="py-3 px-4 text-right">Profile</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {candidates.map((cand) => (
                <tr key={cand.id} className="hover:bg-slate-50">
                  <td className="py-3.5 px-4">
                    <Link
                      to={`/candidates/${cand.id}`}
                      className="font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {cand.full_name}
                    </Link>
                    <div className="text-xs text-slate-500">{cand.email}</div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-600">
                    <div>{cand.location || 'Unspecified'}</div>
                    <div className="text-xs text-slate-400">{cand.phone || '—'}</div>
                  </td>
                  <td className="py-3.5 px-4 text-slate-700">
                    {cand.total_experience_years != null
                      ? `${cand.total_experience_years} yrs`
                      : 'Unspecified'}
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="flex flex-wrap gap-1">
                      {(cand.skills || []).slice(0, 4).map((s) => (
                        <span
                          key={s}
                          className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs"
                        >
                          {s}
                        </span>
                      ))}
                      {(cand.skills || []).length > 4 && (
                        <span className="text-xs text-slate-400">
                          +{cand.skills.length - 4}
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Link
                      to={`/candidates/${cand.id}`}
                      className="px-3 py-1.5 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      View / Edit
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
