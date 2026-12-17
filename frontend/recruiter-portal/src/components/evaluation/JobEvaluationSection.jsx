import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Play, Plus, Trash2 } from 'lucide-react';
import { evaluationApi } from '../../services/evaluationApi';
import { EvaluationCategoryBadge } from './EvaluationBadge';

function splitCsv(text) {
  return text
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function JobEvaluationSection({ jobId }) {
  const queryClient = useQueryClient();

  const [minExp, setMinExp] = useState('');
  const [mandatorySkillsText, setMandatorySkillsText] = useState('');
  const [educationKeywordsText, setEducationKeywordsText] = useState('');
  const [locationsText, setLocationsText] = useState('');
  const [threshold, setThreshold] = useState('60');
  const [preferredSkills, setPreferredSkills] = useState([]);
  const [newPrefSkill, setNewPrefSkill] = useState('');
  const [newPrefWeight, setNewPrefWeight] = useState('1');
  const [feedback, setFeedback] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const { data: activeRule } = useQuery({
    queryKey: ['jobs', jobId, 'rules'],
    queryFn: () => evaluationApi.getJobRules(jobId),
  });

  const { data: ruleVersions = [] } = useQuery({
    queryKey: ['jobs', jobId, 'rules', 'versions'],
    queryFn: () => evaluationApi.listJobRuleVersions(jobId),
  });

  const { data: results = [] } = useQuery({
    queryKey: ['jobs', jobId, 'evaluations'],
    queryFn: () => evaluationApi.listJobEvaluations(jobId),
  });

  useEffect(() => {
    if (activeRule) {
      setMinExp(activeRule.min_experience_years != null ? String(activeRule.min_experience_years) : '');
      setMandatorySkillsText((activeRule.mandatory_skills || []).join(', '));
      setEducationKeywordsText((activeRule.required_education_keywords || []).join(', '));
      setLocationsText((activeRule.preferred_locations || []).join(', '));
      setThreshold(String(activeRule.shortlist_score_threshold ?? 60));
      setPreferredSkills(activeRule.preferred_skills || []);
    }
  }, [activeRule]);

  const saveRulesMutation = useMutation({
    mutationFn: (payload) => evaluationApi.saveJobRules(jobId, payload),
    onSuccess: (saved) => {
      setErrorMsg('');
      setFeedback(`Saved rule version v${saved.version_number}.`);
      queryClient.invalidateQueries({ queryKey: ['jobs', jobId, 'rules'] });
    },
    onError: (err) => setErrorMsg(err.message || 'Failed to save rules.'),
  });

  const runEvalMutation = useMutation({
    mutationFn: () => evaluationApi.runJobEvaluations(jobId),
    onSuccess: (summary) => {
      setErrorMsg('');
      setFeedback(
        `Evaluated ${summary.evaluated_count} applications against v${summary.rule_version_number}: ` +
          `${summary.shortlisted_count} shortlisted, ${summary.needs_review_count} needs review, ` +
          `${summary.not_matched_count} not matched.`
      );
      queryClient.invalidateQueries({ queryKey: ['jobs', jobId, 'evaluations'] });
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err) => setErrorMsg(err.message || 'Failed to run evaluations.'),
  });

  const addPreferredSkill = () => {
    const skill = newPrefSkill.trim();
    if (!skill) return;
    const weight = Number(newPrefWeight) || 1;
    setPreferredSkills((prev) => [...prev, { skill, weight }]);
    setNewPrefSkill('');
    setNewPrefWeight('1');
  };

  const handleSaveRules = (event) => {
    event.preventDefault();
    setFeedback('');
    saveRulesMutation.mutate({
      min_experience_years: minExp === '' ? null : Number(minExp),
      mandatory_skills: splitCsv(mandatorySkillsText),
      preferred_skills: preferredSkills,
      required_education_keywords: splitCsv(educationKeywordsText),
      preferred_locations: splitCsv(locationsText),
      shortlist_score_threshold: Number(threshold) || 60,
    });
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Evaluation Rules{' '}
              {activeRule?.version_number > 0 && (
                <span className="text-xs font-medium text-indigo-600 ml-1">
                  (Active: v{activeRule.version_number})
                </span>
              )}
            </h2>
            <p className="text-xs text-slate-500">
              Configure deterministic scoring criteria. Saving creates a new rule version.
            </p>
          </div>

          <button
            type="button"
            disabled={runEvalMutation.isPending || !(activeRule?.version_number > 0)}
            onClick={() => runEvalMutation.mutate()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            <span>{runEvalMutation.isPending ? 'Evaluating...' : 'Evaluate All Applicants'}</span>
          </button>
        </div>

        {feedback && (
          <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-3 flex items-center gap-2 text-sm text-emerald-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>{feedback}</span>
          </div>
        )}

        {errorMsg && (
          <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSaveRules} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Mandatory Skills (comma-separated)
              </label>
              <input
                type="text"
                value={mandatorySkillsText}
                onChange={(e) => setMandatorySkillsText(e.target.value)}
                placeholder="Python, FastAPI, PostgreSQL"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Required Education Keywords (comma-separated)
              </label>
              <input
                type="text"
                value={educationKeywordsText}
                onChange={(e) => setEducationKeywordsText(e.target.value)}
                placeholder="B.Tech, Bachelor, Computer Science"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Minimum Experience (years)
              </label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="60"
                value={minExp}
                onChange={(e) => setMinExp(e.target.value)}
                placeholder="2"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Shortlist Score Threshold (0–100)
              </label>
              <input
                type="number"
                min="0"
                max="100"
                value={threshold}
                onChange={(e) => setThreshold(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Preferred Locations (optional, comma-separated)
            </label>
            <input
              type="text"
              value={locationsText}
              onChange={(e) => setLocationsText(e.target.value)}
              placeholder="Remote, Bengaluru, Hyderabad"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium text-slate-700">
              Preferred Skills (Weighted)
            </label>
            {preferredSkills.map((item, idx) => (
              <div key={idx} className="flex items-center gap-2 text-sm">
                <span className="px-3 py-1 rounded bg-slate-100 text-slate-800 font-medium">
                  {item.skill}
                </span>
                <span className="text-xs text-slate-500">Weight: {item.weight}</span>
                <button
                  type="button"
                  onClick={() =>
                    setPreferredSkills((prev) => prev.filter((_, i) => i !== idx))
                  }
                  className="text-slate-400 hover:text-rose-600"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
            <div className="flex gap-2">
              <input
                type="text"
                value={newPrefSkill}
                onChange={(e) => setNewPrefSkill(e.target.value)}
                placeholder="Preferred skill (e.g. Docker)"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <input
                type="number"
                step="0.5"
                min="0.5"
                max="100"
                value={newPrefWeight}
                onChange={(e) => setNewPrefWeight(e.target.value)}
                className="w-24 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                title="Weight"
              />
              <button
                type="button"
                onClick={addPreferredSkill}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <Plus className="w-4 h-4" />
                Add
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <span className="text-xs text-slate-400">
              {ruleVersions.length} saved rule version(s)
            </span>
            <button
              type="submit"
              disabled={saveRulesMutation.isPending}
              className="px-4 py-2 rounded-lg bg-slate-900 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {saveRulesMutation.isPending ? 'Saving...' : 'Save Rule Version'}
            </button>
          </div>
        </form>
      </div>

      {/* Evaluated Candidates Shortlist Table */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">
          Evaluated Candidates ({results.length})
        </h2>
        {results.length === 0 ? (
          <p className="text-sm text-slate-500">
            No candidates evaluated for this job yet. Save rules above and click{' '}
            <strong>Evaluate All Applicants</strong>.
          </p>
        ) : (
          <div className="border border-slate-200 rounded-xl overflow-hidden">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase text-slate-500">
                  <th className="py-2.5 px-4">Candidate</th>
                  <th className="py-2.5 px-4">Score</th>
                  <th className="py-2.5 px-4">Category</th>
                  <th className="py-2.5 px-4">Explanation</th>
                  <th className="py-2.5 px-4 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {results.map((r) => (
                  <tr key={r.id}>
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-900">{r.candidate_name}</div>
                      <div className="text-xs text-slate-500">{r.candidate_email}</div>
                    </td>
                    <td className="py-3 px-4 font-bold text-slate-900">{r.overall_score}%</td>
                    <td className="py-3 px-4">
                      <EvaluationCategoryBadge category={r.effective_category} />
                      {r.is_overridden && (
                        <div className="text-[11px] text-amber-700 mt-0.5">Overridden</div>
                      )}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600">{r.summary_reason}</td>
                    <td className="py-3 px-4 text-right">
                      <Link
                        to={`/applications/${r.application_id}`}
                        className="px-3 py-1 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
