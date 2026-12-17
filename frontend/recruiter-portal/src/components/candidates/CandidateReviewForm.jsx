import { useState } from 'react';
import { AlertCircle, Plus, Trash2, X } from 'lucide-react';

function MissingFieldBadge({ field, uncertainFields }) {
  if (!uncertainFields?.includes(field)) return null;
  return (
    <span className="inline-flex items-center gap-1 ml-2 px-2 py-0.5 rounded-full text-[11px] font-medium bg-amber-50 text-amber-700 border border-amber-200">
      <AlertCircle className="w-3 h-3" />
      Missing / review
    </span>
  );
}

export default function CandidateReviewForm({
  initialData,
  uncertainFields = [],
  onSubmit,
  onCancel,
  isSubmitting = false,
  submitError = '',
  submitLabel = 'Save Candidate & Application',
}) {
  const [form, setForm] = useState({
    full_name: initialData?.full_name || '',
    email: initialData?.email || '',
    phone: initialData?.phone || '',
    location: initialData?.location || '',
    total_experience_years:
      initialData?.total_experience_years != null
        ? String(initialData.total_experience_years)
        : '',
    skills: Array.isArray(initialData?.skills) ? initialData.skills : [],
    education: Array.isArray(initialData?.education) ? initialData.education : [],
    work_experience: Array.isArray(initialData?.work_experience)
      ? initialData.work_experience
      : [],
    projects: Array.isArray(initialData?.projects) ? initialData.projects : [],
  });
  const [skillInput, setSkillInput] = useState('');
  const [localError, setLocalError] = useState('');

  const addSkill = () => {
    const cleaned = skillInput.trim();
    if (!cleaned) return;
    if (!form.skills.some((s) => s.toLowerCase() === cleaned.toLowerCase())) {
      setForm((prev) => ({ ...prev, skills: [...prev.skills, cleaned] }));
    }
    setSkillInput('');
  };

  const removeSkill = (skill) => {
    setForm((prev) => ({ ...prev, skills: prev.skills.filter((s) => s !== skill) }));
  };

  const updateItem = (key, idx, field, value) => {
    setForm((prev) => ({
      ...prev,
      [key]: prev[key].map((item, i) => (i === idx ? { ...item, [field]: value } : item)),
    }));
  };

  const addItem = (key, template) => {
    setForm((prev) => ({ ...prev, [key]: [...prev[key], template] }));
  };

  const removeItem = (key, idx) => {
    setForm((prev) => ({ ...prev, [key]: prev[key].filter((_, i) => i !== idx) }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    setLocalError('');

    if (form.full_name.trim().length < 2) {
      setLocalError('Candidate full name must be at least 2 characters.');
      return;
    }
    if (!form.email.trim()) {
      setLocalError('Candidate email address is required.');
      return;
    }

    onSubmit({
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim() || null,
      location: form.location.trim() || null,
      total_experience_years:
        form.total_experience_years === '' ? null : Number(form.total_experience_years),
      skills: form.skills,
      education: form.education
        .filter((e) => e.degree && e.degree.trim())
        .map((e) => ({
          degree: e.degree.trim(),
          institution: e.institution?.trim() || null,
          graduation_year: e.graduation_year ? Number(e.graduation_year) : null,
        })),
      work_experience: form.work_experience
        .filter((w) => w.designation?.trim() || w.company?.trim())
        .map((w) => ({
          designation: w.designation?.trim() || null,
          company: w.company?.trim() || null,
          start_date: w.start_date?.trim() || null,
          end_date: w.end_date?.trim() || null,
          description: w.description?.trim() || null,
        })),
      projects: form.projects
        .filter((p) => p.name && p.name.trim())
        .map((p) => ({
          name: p.name.trim(),
          description: p.description?.trim() || null,
        })),
      confirmed: true,
    });
  };

  const errorText = localError || submitError;

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {errorText && (
        <div
          role="alert"
          className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700"
        >
          {errorText}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Full Name *
            <MissingFieldBadge field="full_name" uncertainFields={uncertainFields} />
          </label>
          <input
            type="text"
            required
            value={form.full_name}
            onChange={(e) => setForm((p) => ({ ...p, full_name: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Email *
            <MissingFieldBadge field="email" uncertainFields={uncertainFields} />
          </label>
          <input
            type="email"
            required
            value={form.email}
            onChange={(e) => setForm((p) => ({ ...p, email: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Phone
            <MissingFieldBadge field="phone" uncertainFields={uncertainFields} />
          </label>
          <input
            type="text"
            value={form.phone}
            onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Total Experience (yrs)
          </label>
          <input
            type="number"
            step="0.1"
            min="0"
            max="60"
            value={form.total_experience_years}
            onChange={(e) => setForm((p) => ({ ...p, total_experience_years: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">
          Skills
          <MissingFieldBadge field="skills" uncertainFields={uncertainFields} />
        </label>
        <div className="flex flex-wrap gap-2 mb-2">
          {form.skills.map((skill) => (
            <span
              key={skill}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200"
            >
              {skill}
              <button type="button" onClick={() => removeSkill(skill)}>
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={skillInput}
            onChange={(e) => setSkillInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                addSkill();
              }
            }}
            placeholder="Add skill..."
            className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          />
          <button
            type="button"
            onClick={addSkill}
            className="px-3 py-1.5 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Add
          </button>
        </div>
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium text-slate-700">Education</span>
          <button
            type="button"
            onClick={() => addItem('education', { degree: '', institution: '', graduation_year: '' })}
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600"
          >
            <Plus className="w-3.5 h-3.5" />
            Add
          </button>
        </div>
        {form.education.map((edu, idx) => (
          <div key={idx} className="grid grid-cols-12 gap-2 items-center">
            <input
              type="text"
              placeholder="Degree"
              value={edu.degree || ''}
              onChange={(e) => updateItem('education', idx, 'degree', e.target.value)}
              className="col-span-5 rounded border border-slate-300 px-2.5 py-1.5 text-sm"
            />
            <input
              type="text"
              placeholder="Institution"
              value={edu.institution || ''}
              onChange={(e) => updateItem('education', idx, 'institution', e.target.value)}
              className="col-span-4 rounded border border-slate-300 px-2.5 py-1.5 text-sm"
            />
            <input
              type="number"
              placeholder="Year"
              value={edu.graduation_year || ''}
              onChange={(e) => updateItem('education', idx, 'graduation_year', e.target.value)}
              className="col-span-2 rounded border border-slate-300 px-2.5 py-1.5 text-sm"
            />
            <button
              type="button"
              onClick={() => removeItem('education', idx)}
              className="col-span-1 text-slate-400 hover:text-rose-600 flex justify-center"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200">
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={isSubmitting}
          className="px-5 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {isSubmitting ? 'Saving...' : submitLabel}
        </button>
      </div>
    </form>
  );
}
