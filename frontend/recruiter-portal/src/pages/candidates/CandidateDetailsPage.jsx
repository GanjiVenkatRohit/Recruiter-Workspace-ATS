import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CheckCircle2 } from 'lucide-react';
import { candidatesApi } from '../../services/candidatesApi';
import CandidateReviewForm from '../../components/candidates/CandidateReviewForm';
import { formatAppStatus } from '../../components/evaluation/EvaluationBadge';

export default function CandidateDetailsPage() {
  const { candidateId } = useParams();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');
  const [saveError, setSaveError] = useState('');

  const { data: candidate, isLoading, isError, error } = useQuery({
    queryKey: ['candidates', candidateId],
    queryFn: () => candidatesApi.get(candidateId),
  });

  const updateMutation = useMutation({
    mutationFn: (payload) => candidatesApi.update(candidateId, payload),
    onSuccess: () => {
      setSaveError('');
      setSaveMessage('Candidate profile updated.');
      setEditing(false);
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
      queryClient.invalidateQueries({ queryKey: ['applications'] });
    },
    onError: (err) => {
      setSaveError(err.message || 'Failed to update candidate profile.');
    },
  });

  if (isLoading) {
    return <div className="text-sm text-slate-600">Loading candidate profile...</div>;
  }

  if (isError || !candidate) {
    return (
      <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
        {error?.message || 'Candidate not found.'}
      </div>
    );
  }

  return (
    <div className="max-w-4xl space-y-6">
      <Link
        to="/candidates"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="w-4 h-4" />
        <span>Back to Candidates</span>
      </Link>

      {saveMessage && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-3 flex items-center gap-2 text-sm text-emerald-800">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>{saveMessage}</span>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{candidate.full_name}</h1>
            <p className="text-sm text-slate-600 mt-1">
              {candidate.email}
              {candidate.phone ? ` · ${candidate.phone}` : ''}
              {candidate.location ? ` · ${candidate.location}` : ''}
            </p>
          </div>
          {!editing && (
            <button
              type="button"
              onClick={() => {
                setSaveMessage('');
                setEditing(true);
              }}
              className="px-4 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Correct Profile Details
            </button>
          )}
        </div>

        {editing ? (
          <CandidateReviewForm
            key={candidate.updated_at}
            initialData={candidate}
            isSubmitting={updateMutation.isPending}
            submitError={saveError}
            submitLabel="Save Profile Changes"
            onCancel={() => setEditing(false)}
            onSubmit={(reviewed) =>
              updateMutation.mutate({
                full_name: reviewed.full_name,
                phone: reviewed.phone,
                location: reviewed.location,
                total_experience_years: reviewed.total_experience_years,
                skills: reviewed.skills,
                education: reviewed.education,
                work_experience: reviewed.work_experience,
                projects: reviewed.projects,
              })
            }
          />
        ) : (
          <div className="space-y-4 pt-4 border-t border-slate-200 text-sm">
            <div>
              <span className="text-xs font-semibold uppercase text-slate-400">
                Total Experience
              </span>
              <p className="text-slate-800 mt-1">
                {candidate.total_experience_years != null
                  ? `${candidate.total_experience_years} years`
                  : 'Unspecified'}
              </p>
            </div>

            <div>
              <span className="text-xs font-semibold uppercase text-slate-400">Skills</span>
              <div className="flex flex-wrap gap-1.5 mt-1.5">
                {(candidate.skills || []).length > 0 ? (
                  candidate.skills.map((skill) => (
                    <span
                      key={skill}
                      className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <span className="text-slate-500">No skills recorded.</span>
                )}
              </div>
            </div>

            <div>
              <span className="text-xs font-semibold uppercase text-slate-400">Education</span>
              {(candidate.education || []).length > 0 ? (
                <ul className="mt-1.5 space-y-1 text-slate-700">
                  {candidate.education.map((edu, idx) => (
                    <li key={idx}>
                      {edu.degree}
                      {edu.institution ? ` — ${edu.institution}` : ''}
                      {edu.graduation_year ? ` (${edu.graduation_year})` : ''}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-slate-500 mt-1">No education recorded.</p>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">
          Job Applications ({candidate.applications?.length || 0})
        </h2>
        {(candidate.applications || []).length === 0 ? (
          <p className="text-sm text-slate-500">No applications yet.</p>
        ) : (
          <div className="divide-y divide-slate-200">
            {candidate.applications.map((app) => (
              <div key={app.application_id} className="py-3 flex items-center justify-between">
                <div>
                  <Link
                    to={`/applications/${app.application_id}`}
                    className="font-medium text-indigo-600 hover:text-indigo-700"
                  >
                    {app.job_title}
                  </Link>
                  <div className="text-xs text-slate-500">
                    Source: <code>{app.source}</code> &bull; Stage: {formatAppStatus(app.status)}
                  </div>
                </div>
                <Link
                  to={`/applications/${app.application_id}`}
                  className="px-3 py-1 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Open Application
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
