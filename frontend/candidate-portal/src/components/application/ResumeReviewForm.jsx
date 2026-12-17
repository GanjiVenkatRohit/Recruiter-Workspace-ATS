import { useState } from 'react';
import { AlertCircle, Plus, Trash2, X } from 'lucide-react';

function UncertainBadge({ field, uncertainFields }) {
  if (!uncertainFields?.includes(field)) return null;
  return (
    <span className="inline-flex items-center gap-1 ml-2 px-2 py-0.5 rounded-full text-[11px] font-medium bg-amber-50 text-amber-700 border border-amber-200">
      <AlertCircle className="w-3 h-3" />
      Needs review
    </span>
  );
}

export default function ResumeReviewForm({
  initialData,
  uncertainFields = [],
  onSubmit,
  isSubmitting = false,
  submitError = '',
  submitLabel = 'Confirm & Submit Application',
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
    work_experience: Array.isArray(initialData?.work_experience) ? initialData.work_experience : [],
    projects: Array.isArray(initialData?.projects) ? initialData.projects : [],
  });
  const [skillInput, setSkillInput] = useState('');
  const [confirmed, setConfirmed] = useState(false);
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
    setForm((prev) => ({
      ...prev,
      skills: prev.skills.filter((item) => item !== skill),
    }));
  };

  const updateListItem = (listKey, index, field, value) => {
    setForm((prev) => ({
      ...prev,
      [listKey]: prev[listKey].map((item, idx) =>
        idx === index ? { ...item, [field]: value } : item
      ),
    }));
  };

  const addListItem = (listKey, template) => {
    setForm((prev) => ({
      ...prev,
      [listKey]: [...prev[listKey], template],
    }));
  };

  const removeListItem = (listKey, index) => {
    setForm((prev) => ({
      ...prev,
      [listKey]: prev[listKey].filter((_, idx) => idx !== index),
    }));
  };

  const handleFormSubmit = (event) => {
    event.preventDefault();
    setLocalError('');

    if (form.full_name.trim().length < 2) {
      setLocalError('Please provide your full name (at least 2 characters).');
      return;
    }
    if (!form.email.trim()) {
      setLocalError('Please provide a valid email address.');
      return;
    }
    if (!confirmed) {
      setLocalError('Please confirm that you have reviewed your extracted information.');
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

  const errorBanner = localError || submitError;

  return (
    <form onSubmit={handleFormSubmit} className="space-y-6">
      {uncertainFields.length > 0 && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-sm text-amber-800">
          <div className="font-semibold flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>Please review highlighted fields</span>
          </div>
          <p className="mt-1 text-xs text-amber-700">
            Some details could not be confidently extracted from your resume ({uncertainFields.join(', ')}). Fill in or correct any missing information below before submitting.
          </p>
        </div>
      )}

      {errorBanner && (
        <div
          role="alert"
          className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700"
        >
          {errorBanner}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h3 className="text-base font-semibold text-slate-900">Personal Information</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Full Name *
              <UncertainBadge field="full_name" uncertainFields={uncertainFields} />
            </label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm((p) => ({ ...p, full_name: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Email Address *
              <UncertainBadge field="email" uncertainFields={uncertainFields} />
            </label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm((p) => ({ ...p, email: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Phone Number
              <UncertainBadge field="phone" uncertainFields={uncertainFields} />
            </label>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))}
              placeholder="+91 98765 43210"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Location</label>
            <input
              type="text"
              value={form.location}
              onChange={(e) => setForm((p) => ({ ...p, location: e.target.value }))}
              placeholder="City, Country"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h3 className="text-base font-semibold text-slate-900">Professional Information</h3>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Total Experience (years)
          </label>
          <input
            type="number"
            step="0.1"
            min="0"
            max="60"
            value={form.total_experience_years}
            onChange={(e) => setForm((p) => ({ ...p, total_experience_years: e.target.value }))}
            className="w-48 rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Skills
            <UncertainBadge field="skills" uncertainFields={uncertainFields} />
          </label>
          <div className="flex flex-wrap gap-2 mb-2">
            {form.skills.map((skill) => (
              <span
                key={skill}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200"
              >
                {skill}
                <button
                  type="button"
                  onClick={() => removeSkill(skill)}
                  className="hover:text-indigo-900"
                  aria-label={`Remove ${skill}`}
                >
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
              placeholder="Add a skill and press Enter"
              className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
            <button
              type="button"
              onClick={addSkill}
              className="px-3.5 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Add Skill
            </button>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-900">
            Education
            <UncertainBadge field="education" uncertainFields={uncertainFields} />
          </h3>
          <button
            type="button"
            onClick={() =>
              addListItem('education', { degree: '', institution: '', graduation_year: '' })
            }
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Education
          </button>
        </div>

        {form.education.length === 0 ? (
          <p className="text-xs text-slate-500">No education entries extracted.</p>
        ) : (
          <div className="space-y-3">
            {form.education.map((edu, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center bg-slate-50 p-3 rounded-lg"
              >
                <input
                  type="text"
                  placeholder="Degree (e.g. B.Tech CS)"
                  value={edu.degree || ''}
                  onChange={(e) => updateListItem('education', idx, 'degree', e.target.value)}
                  className="sm:col-span-4 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
                <input
                  type="text"
                  placeholder="Institution"
                  value={edu.institution || ''}
                  onChange={(e) => updateListItem('education', idx, 'institution', e.target.value)}
                  className="sm:col-span-5 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
                <input
                  type="number"
                  placeholder="Year"
                  value={edu.graduation_year || ''}
                  onChange={(e) =>
                    updateListItem('education', idx, 'graduation_year', e.target.value)
                  }
                  className="sm:col-span-2 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
                <button
                  type="button"
                  onClick={() => removeListItem('education', idx)}
                  className="sm:col-span-1 text-slate-400 hover:text-rose-600 flex justify-center"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-900">
            Work Experience
            <UncertainBadge field="work_experience" uncertainFields={uncertainFields} />
          </h3>
          <button
            type="button"
            onClick={() =>
              addListItem('work_experience', {
                designation: '',
                company: '',
                start_date: '',
                end_date: '',
                description: '',
              })
            }
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Experience
          </button>
        </div>

        {form.work_experience.length === 0 ? (
          <p className="text-xs text-slate-500">No work experience entries extracted.</p>
        ) : (
          <div className="space-y-3">
            {form.work_experience.map((exp, idx) => (
              <div key={idx} className="bg-slate-50 p-3 rounded-lg space-y-2">
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                  <input
                    type="text"
                    placeholder="Designation"
                    value={exp.designation || ''}
                    onChange={(e) =>
                      updateListItem('work_experience', idx, 'designation', e.target.value)
                    }
                    className="sm:col-span-4 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Company"
                    value={exp.company || ''}
                    onChange={(e) =>
                      updateListItem('work_experience', idx, 'company', e.target.value)
                    }
                    className="sm:col-span-3 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Start"
                    value={exp.start_date || ''}
                    onChange={(e) =>
                      updateListItem('work_experience', idx, 'start_date', e.target.value)
                    }
                    className="sm:col-span-2 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                  />
                  <input
                    type="text"
                    placeholder="End"
                    value={exp.end_date || ''}
                    onChange={(e) =>
                      updateListItem('work_experience', idx, 'end_date', e.target.value)
                    }
                    className="sm:col-span-2 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => removeListItem('work_experience', idx)}
                    className="sm:col-span-1 text-slate-400 hover:text-rose-600 flex justify-center"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <textarea
                  rows={2}
                  placeholder="Role summary"
                  value={exp.description || ''}
                  onChange={(e) =>
                    updateListItem('work_experience', idx, 'description', e.target.value)
                  }
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-900">Projects</h3>
          <button
            type="button"
            onClick={() => addListItem('projects', { name: '', description: '' })}
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Project
          </button>
        </div>

        {form.projects.length === 0 ? (
          <p className="text-xs text-slate-500">No projects extracted.</p>
        ) : (
          <div className="space-y-3">
            {form.projects.map((proj, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center bg-slate-50 p-3 rounded-lg"
              >
                <input
                  type="text"
                  placeholder="Project Name"
                  value={proj.name || ''}
                  onChange={(e) => updateListItem('projects', idx, 'name', e.target.value)}
                  className="sm:col-span-4 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
                <input
                  type="text"
                  placeholder="Description"
                  value={proj.description || ''}
                  onChange={(e) => updateListItem('projects', idx, 'description', e.target.value)}
                  className="sm:col-span-7 rounded border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
                />
                <button
                  type="button"
                  onClick={() => removeListItem('projects', idx)}
                  className="sm:col-span-1 text-slate-400 hover:text-rose-600 flex justify-center"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <label className="flex items-start gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
            className="mt-1 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          <span className="text-sm text-slate-700">
            I have reviewed the extracted information above, corrected any missing or inaccurate
            details, and confirm this application is ready to submit.
          </span>
        </label>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-6 py-2.5 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 transition-colors disabled:opacity-50"
          >
            {isSubmitting ? 'Submitting...' : submitLabel}
          </button>
        </div>
      </div>
    </form>
  );
}
