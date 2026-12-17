import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Download, Play } from 'lucide-react';
import { applicationsApi } from '../../services/applicationsApi';
import { evaluationApi } from '../../services/evaluationApi';
import {
  APPLICATION_STATUSES,
  CriterionStatusBadge,
  EvaluationCategoryBadge,
} from '../../components/evaluation/EvaluationBadge';

export default function ApplicationDetailsPage() {
  const { applicationId } = useParams();
  const queryClient = useQueryClient();

  const [noteInput, setNoteInput] = useState('');
  const [overrideOpen, setOverrideOpen] = useState(false);
  const [overrideCategory, setOverrideCategory] = useState('shortlisted');
  const [overrideReason, setOverrideReason] = useState('');
  const [actionError, setActionError] = useState('');

  const { data: app, isLoading, isError, error } = useQuery({
    queryKey: ['applications', applicationId],
    queryFn: () => applicationsApi.get(applicationId),
  });

  const refreshAll = () => {
    setActionError('');
    queryClient.invalidateQueries({ queryKey: ['applications'] });
    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
  };

  const statusMutation = useMutation({
    mutationFn: (status) => applicationsApi.updateStatus(applicationId, status),
    onSuccess: refreshAll,
    onError: (err) => setActionError(err.message || 'Failed to update status.'),
  });

  const noteMutation = useMutation({
    mutationFn: (content) => applicationsApi.addNote(applicationId, content),
    onSuccess: () => {
      setNoteInput('');
      refreshAll();
    },
    onError: (err) => setActionError(err.message || 'Failed to add note.'),
  });

  const evaluateMutation = useMutation({
    mutationFn: () => evaluationApi.evaluateApplication(applicationId),
    onSuccess: refreshAll,
    onError: (err) => setActionError(err.message || 'Failed to evaluate application.'),
  });

  const overrideMutation = useMutation({
    mutationFn: (payload) => evaluationApi.overrideEvaluation(applicationId, payload),
    onSuccess: () => {
      setOverrideOpen(false);
      setOverrideReason('');
      refreshAll();
    },
    onError: (err) => setActionError(err.message || 'Failed to save override.'),
  });

  if (isLoading) {
    return <div className="text-sm text-slate-600">Loading application details...</div>;
  }

  if (isError || !app) {
    return (
      <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
        {error?.message || 'Application not found.'}
      </div>
    );
  }

  const evalResult = app.latest_evaluation;
  const confirmed = app.confirmed_data || {};

  return (
    <div className="max-w-5xl space-y-6">
      <Link
        to="/applications"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="w-4 h-4" />
        <span>Back to Applications</span>
      </Link>

      {actionError && (
        <div
          role="alert"
          className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700"
        >
          {actionError}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col md:flex-row md:items-start md:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{app.candidate?.full_name}</h1>
            <code className="text-xs bg-slate-100 px-2 py-0.5 rounded text-slate-700">
              {app.source}
            </code>
          </div>
          <p className="text-sm text-slate-600 mt-1">
            {app.candidate?.email}
            {app.candidate?.phone ? ` · ${app.candidate.phone}` : ''} &bull; Applied for{' '}
            <Link to={`/jobs/${app.job_id}`} className="font-medium text-indigo-600 hover:underline">
              {app.job_title}
            </Link>
          </p>
          <div className="mt-2 flex flex-wrap gap-3 text-xs">
            <Link
              to={`/candidates/${app.candidate_id}`}
              className="font-medium text-indigo-600 hover:underline"
            >
              Open Candidate Profile
            </Link>
            {app.resume_id && (
              <a
                href={applicationsApi.getResumeDownloadUrl(app.resume_id)}
                className="inline-flex items-center gap-1 font-medium text-slate-700 hover:text-slate-900"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download Resume ({app.resume_filename || 'file'})</span>
              </a>
            )}
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <select
            aria-label="Application stage"
            value={app.status}
            disabled={statusMutation.isPending}
            onChange={(e) => statusMutation.mutate(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white font-medium"
          >
            {APPLICATION_STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={evaluateMutation.isPending}
            onClick={() => evaluateMutation.mutate()}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            <span>{evaluateMutation.isPending ? 'Evaluating...' : 'Run Evaluation'}</span>
          </button>
        </div>
      </div>

      {/* Rule-Based Evaluation Section */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Rule-Based Evaluation</h2>
            <p className="text-xs text-slate-500">
              Deterministic scoring explains each criterion. Recruiters retain final decision
              control.
            </p>
          </div>
          {evalResult && (
            <div className="flex items-center gap-3">
              <EvaluationCategoryBadge category={evalResult.effective_category} />
              <span className="text-lg font-bold text-slate-900">{evalResult.overall_score}%</span>
              <button
                type="button"
                onClick={() => setOverrideOpen((v) => !v)}
                className="px-3 py-1 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Override
              </button>
            </div>
          )}
        </div>

        {!evalResult ? (
          <p className="text-sm text-slate-500">
            Not evaluated yet. Configure rules on{' '}
            <Link to={`/jobs/${app.job_id}`} className="text-indigo-600 underline">
              the job page
            </Link>{' '}
            and click <strong>Run Evaluation</strong>.
          </p>
        ) : (
          <div className="space-y-4">
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-sm text-slate-700 space-y-1">
              <div>
                <span className="font-medium">Summary (Rule v{evalResult.rule_version_number}):</span>{' '}
                {evalResult.summary_reason}
              </div>
              {evalResult.is_overridden && (
                <div className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5 mt-2">
                  <strong>Recruiter Override → {evalResult.override_category}:</strong>{' '}
                  {evalResult.override_reason}
                </div>
              )}
            </div>

            {overrideOpen && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  overrideMutation.mutate({
                    category: overrideCategory,
                    reason: overrideReason.trim(),
                  });
                }}
                className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4 space-y-3"
              >
                <div className="text-sm font-semibold text-slate-900">
                  Override System Recommendation
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <select
                    value={overrideCategory}
                    onChange={(e) => setOverrideCategory(e.target.value)}
                    className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                  >
                    <option value="shortlisted">Shortlisted / Meets Criteria</option>
                    <option value="needs_review">Needs Review</option>
                    <option value="not_matched">Not Matched</option>
                  </select>
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={overrideReason}
                    onChange={(e) => setOverrideReason(e.target.value)}
                    placeholder="Required reason for override..."
                    className="sm:col-span-2 px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                  />
                </div>
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setOverrideOpen(false)}
                    className="px-3 py-1.5 rounded border border-slate-300 text-xs font-medium text-slate-700 bg-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={overrideMutation.isPending}
                    className="px-4 py-1.5 rounded bg-indigo-600 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Save Override
                  </button>
                </div>
              </form>
            )}

            <div className="border border-slate-200 rounded-xl overflow-hidden">
              <table className="w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase text-slate-500">
                    <th className="py-2.5 px-4">Criterion</th>
                    <th className="py-2.5 px-4">Status</th>
                    <th className="py-2.5 px-4">Score</th>
                    <th className="py-2.5 px-4">Explanation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {evalResult.details.map((d) => (
                    <tr key={d.criterion_key}>
                      <td className="py-2.5 px-4 font-medium text-slate-900">
                        {d.criterion_label}
                        {d.is_mandatory && (
                          <span className="ml-1.5 text-[10px] uppercase text-slate-400">
                            (Mandatory)
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-4">
                        <CriterionStatusBadge status={d.status} />
                      </td>
                      <td className="py-2.5 px-4 text-slate-700">
                        {d.score} / {d.max_score}
                      </td>
                      <td className="py-2.5 px-4 text-slate-600 text-xs">{d.explanation}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Confirmed Submission Snapshot + Notes + Timeline */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Confirmed Application Snapshot</h2>
          <div className="text-sm space-y-3">
            <div>
              <span className="text-xs font-semibold uppercase text-slate-400">Experience</span>
              <p className="text-slate-800 mt-0.5">
                {confirmed.total_experience_years != null
                  ? `${confirmed.total_experience_years} years`
                  : 'Not specified'}
              </p>
            </div>
            <div>
              <span className="text-xs font-semibold uppercase text-slate-400">Skills</span>
              <div className="flex flex-wrap gap-1.5 mt-1">
                {(confirmed.skills || []).map((s) => (
                  <span key={s} className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs">
                    {s}
                  </span>
                ))}
              </div>
            </div>
            {(confirmed.work_experience || []).length > 0 && (
              <div>
                <span className="text-xs font-semibold uppercase text-slate-400">
                  Work Experience
                </span>
                <ul className="mt-1 space-y-1.5 text-xs text-slate-700">
                  {confirmed.work_experience.map((w, idx) => (
                    <li key={idx}>
                      <strong>{w.designation || 'Role'}</strong>
                      {w.company ? ` at ${w.company}` : ''} ({w.start_date || '?'} –{' '}
                      {w.end_date || '?'})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Recruiter Notes &amp; Timeline</h2>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!noteInput.trim()) return;
              noteMutation.mutate(noteInput.trim());
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={noteInput}
              onChange={(e) => setNoteInput(e.target.value)}
              placeholder="Add an internal recruiter note..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={noteMutation.isPending}
              className="px-4 py-2 rounded-lg bg-slate-900 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              Add Note
            </button>
          </form>

          {(app.notes || []).length > 0 && (
            <div className="space-y-2 pt-2">
              {app.notes.map((n) => (
                <div key={n.id} className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-sm">
                  <p className="text-slate-800">{n.content}</p>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {n.author_name} &bull; {new Date(n.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="pt-3 border-t border-slate-200 space-y-2">
            <div className="text-xs font-semibold uppercase text-slate-400">Activity History</div>
            {(app.activities || []).map((act) => (
              <div key={act.id} className="text-xs text-slate-600 flex justify-between gap-2">
                <span>{act.details}</span>
                <span className="text-slate-400 shrink-0">
                  {new Date(act.created_at).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
