import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { jobsApi } from '../../services/jobsApi';
import RichTextEditor from '../../components/jobs/RichTextEditor';

function plainTextLength(html) {
  return html
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/\s+/g, ' ')
    .trim().length;
}

const INITIAL_FORM = {
  title: '',
  department: '',
  location: '',
  employment_type: 'full_time',
  min_experience_years: '',
  max_experience_years: '',
  description: '',
};

export default function JobFormPage() {
  const { jobId } = useParams();
  const isEditing = Boolean(jobId);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [formError, setFormError] = useState('');

  const { data: existingJob, isLoading: loadingJob } = useQuery({
    queryKey: ['jobs', jobId],
    queryFn: () => jobsApi.get(jobId),
    enabled: isEditing,
  });

  useEffect(() => {
    if (existingJob) {
      setForm({
        title: existingJob.title || '',
        department: existingJob.department || '',
        location: existingJob.location || '',
        employment_type: existingJob.employment_type || 'full_time',
        min_experience_years:
          existingJob.min_experience_years != null ? String(existingJob.min_experience_years) : '',
        max_experience_years:
          existingJob.max_experience_years != null ? String(existingJob.max_experience_years) : '',
        description: existingJob.description || '',
      });
    }
  }, [existingJob]);

  const saveMutation = useMutation({
    mutationFn: ({ payload }) =>
      isEditing ? jobsApi.update(jobId, payload) : jobsApi.create(payload),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      navigate(`/jobs/${saved.id}`, { replace: true });
    },
    onError: (err) => {
      setFormError(err.message || 'Unable to save job.');
    },
  });

  const handleChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const submitForm = (publishImmediately = false) => {
    setFormError('');
    if (form.title.trim().length < 2) {
      setFormError('Job title must be at least 2 characters.');
      return;
    }
    if (plainTextLength(form.description) < 10) {
      setFormError('Job description must contain at least 10 characters of text.');
      return;
    }

    const minExp = form.min_experience_years === '' ? null : Number(form.min_experience_years);
    const maxExp = form.max_experience_years === '' ? null : Number(form.max_experience_years);
    if (minExp !== null && maxExp !== null && minExp > maxExp) {
      setFormError('Minimum experience cannot exceed maximum experience.');
      return;
    }

    const payload = {
      title: form.title.trim(),
      department: form.department.trim() || null,
      location: form.location.trim() || null,
      employment_type: form.employment_type,
      min_experience_years: minExp,
      max_experience_years: maxExp,
      description: form.description.trim(),
      ...(isEditing ? {} : { publish_immediately: publishImmediately }),
    };

    saveMutation.mutate({ payload });
  };

  if (isEditing && loadingJob) {
    return <div className="text-sm text-slate-600">Loading job details...</div>;
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <Link
          to="/jobs"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Jobs</span>
        </Link>
        <h1 className="text-2xl font-bold text-slate-900 mt-2">
          {isEditing ? 'Edit Job' : 'Create New Job'}
        </h1>
      </div>

      {formError && (
        <div
          role="alert"
          className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700"
        >
          {formError}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitForm(false);
        }}
        className="bg-white rounded-xl border border-slate-200 p-6 space-y-5 shadow-sm"
      >
        <div>
          <label htmlFor="title" className="block text-sm font-medium text-slate-700 mb-1">
            Job Title *
          </label>
          <input
            id="title"
            type="text"
            required
            value={form.title}
            onChange={handleChange('title')}
            placeholder="e.g. Backend Python Engineer"
            className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="department" className="block text-sm font-medium text-slate-700 mb-1">
              Department
            </label>
            <input
              id="department"
              type="text"
              value={form.department}
              onChange={handleChange('department')}
              placeholder="Engineering"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label htmlFor="location" className="block text-sm font-medium text-slate-700 mb-1">
              Location
            </label>
            <input
              id="location"
              type="text"
              value={form.location}
              onChange={handleChange('location')}
              placeholder="Remote / Bengaluru"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label
              htmlFor="employment_type"
              className="block text-sm font-medium text-slate-700 mb-1"
            >
              Employment Type
            </label>
            <select
              id="employment_type"
              value={form.employment_type}
              onChange={handleChange('employment_type')}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm bg-white focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            >
              <option value="full_time">Full-time</option>
              <option value="part_time">Part-time</option>
              <option value="contract">Contract</option>
              <option value="internship">Internship</option>
            </select>
          </div>

          <div>
            <label htmlFor="min_exp" className="block text-sm font-medium text-slate-700 mb-1">
              Min Experience (yrs)
            </label>
            <input
              id="min_exp"
              type="number"
              min="0"
              max="60"
              value={form.min_experience_years}
              onChange={handleChange('min_experience_years')}
              placeholder="0"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div>
            <label htmlFor="max_exp" className="block text-sm font-medium text-slate-700 mb-1">
              Max Experience (yrs)
            </label>
            <input
              id="max_exp"
              type="number"
              min="0"
              max="60"
              value={form.max_experience_years}
              onChange={handleChange('max_experience_years')}
              placeholder="5"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Job Description *
          </label>
          <RichTextEditor
            value={form.description}
            onChange={(html) => setForm((prev) => ({ ...prev, description: html }))}
            placeholder="Describe responsibilities, required skills, and role expectations..."
          />
          <p className="text-xs text-slate-400 mt-1">
            Use the toolbar to format section headings, bold text, and bullet lists.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-3 pt-2 border-t border-slate-200">
          <Link
            to="/jobs"
            className="px-4 py-2 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={saveMutation.isPending}
            className="px-4 py-2 rounded-lg bg-slate-900 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {isEditing ? 'Save Changes' : 'Save as Draft'}
          </button>
          {!isEditing && (
            <button
              type="button"
              disabled={saveMutation.isPending}
              onClick={() => submitForm(true)}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Create &amp; Publish
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
