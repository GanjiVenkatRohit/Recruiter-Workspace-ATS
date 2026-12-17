import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Files, Upload } from 'lucide-react';
import { jobsApi } from '../../services/jobsApi';
import { applicationsApi } from '../../services/applicationsApi';
import CandidateReviewForm from '../../components/candidates/CandidateReviewForm';

const BATCH_STATUS_BADGE = {
  application_created: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  needs_review: 'bg-amber-50 text-amber-700 border-amber-200',
  duplicate: 'bg-slate-100 text-slate-700 border-slate-200',
  failed: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function ManualResumeUploadPage() {
  const queryClient = useQueryClient();
  const [mode, setMode] = useState('single'); // 'single' | 'bulk'
  const [selectedJobId, setSelectedJobId] = useState('');

  // Single upload review state
  const [parsedSingle, setParsedSingle] = useState(null);
  const [singleError, setSingleError] = useState('');
  const [saveSuccess, setSaveSuccess] = useState(null);

  // Bulk upload state
  const [bulkResult, setBulkResult] = useState(null);
  const [bulkError, setBulkError] = useState('');
  const [reviewingBulkItem, setReviewingBulkItem] = useState(null);

  const { data: jobsData, isLoading: loadingJobs } = useQuery({
    queryKey: ['jobs', { pageSize: 100 }],
    queryFn: () => jobsApi.list({ pageSize: 100 }),
  });

  const activeJobs = (jobsData?.items || []).filter((j) => j.status !== 'archived');

  const invalidateWorkspace = () => {
    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    queryClient.invalidateQueries({ queryKey: ['applications'] });
  };

  const parseSingleMutation = useMutation({
    mutationFn: (file) => applicationsApi.parseManualResume(file, selectedJobId),
    onSuccess: (data) => {
      setSingleError('');
      setSaveSuccess(null);
      setParsedSingle(data);
    },
    onError: (err) => {
      setSingleError(err.message || 'Could not parse the uploaded resume.');
    },
  });

  const saveManualMutation = useMutation({
    mutationFn: (payload) => applicationsApi.createManualApplication(payload),
    onSuccess: (savedApp) => {
      setSingleError('');
      setSaveSuccess(savedApp);
      setParsedSingle(null);
      if (reviewingBulkItem && bulkResult) {
        setBulkResult((prev) => ({
          ...prev,
          created_count: prev.created_count + 1,
          needs_review_count: Math.max(0, prev.needs_review_count - 1),
          results: prev.results.map((item) =>
            item.resume_id === reviewingBulkItem.resume_id
              ? { ...item, status: 'application_created', application_id: savedApp.id, error: null }
              : item
          ),
        }));
        setReviewingBulkItem(null);
      }
      invalidateWorkspace();
    },
    onError: (err) => {
      setSingleError(err.message || 'Could not save candidate application.');
    },
  });

  const bulkUploadMutation = useMutation({
    mutationFn: (files) => applicationsApi.bulkUploadResumes(selectedJobId, files),
    onSuccess: (summary) => {
      setBulkError('');
      setBulkResult(summary);
      invalidateWorkspace();
    },
    onError: (err) => {
      setBulkError(err.message || 'Bulk upload failed.');
    },
  });

  const handleSingleFile = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!selectedJobId) {
      setSingleError('Please select a target job first.');
      return;
    }
    setSingleError('');
    parseSingleMutation.mutate(file);
  };

  const handleBulkFiles = (event) => {
    const files = Array.from(event.target.files || []);
    if (files.length === 0) return;
    if (!selectedJobId) {
      setBulkError('Please select a target job first.');
      return;
    }
    setBulkError('');
    setReviewingBulkItem(null);
    bulkUploadMutation.mutate(files);
  };

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Manual Resume Upload</h1>
        <p className="text-sm text-slate-600 mt-1">
          Upload candidate resumes manually (single with full review, or multiple files in bulk)
          and link them to a job opening.
        </p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
          <div>
            <label htmlFor="target-job" className="block text-sm font-medium text-slate-700 mb-1">
              Target Job Opening *
            </label>
            <select
              id="target-job"
              value={selectedJobId}
              onChange={(e) => {
                setSelectedJobId(e.target.value);
                setParsedSingle(null);
                setBulkResult(null);
                setReviewingBulkItem(null);
                setSaveSuccess(null);
              }}
              disabled={loadingJobs}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm bg-white focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            >
              <option value="">Select a job...</option>
              {activeJobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title} ({job.status})
                </option>
              ))}
            </select>
          </div>

          <div className="flex rounded-lg border border-slate-200 p-1 bg-slate-50 w-fit">
            <button
              type="button"
              onClick={() => {
                setMode('single');
                setReviewingBulkItem(null);
                setSingleError('');
              }}
              className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors ${
                mode === 'single' ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600'
              }`}
            >
              Single Upload &amp; Review
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('bulk');
                setParsedSingle(null);
                setBulkError('');
              }}
              className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors ${
                mode === 'bulk' ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600'
              }`}
            >
              Bulk Upload
            </button>
          </div>
        </div>

        {activeJobs.length === 0 && !loadingJobs && (
          <div className="rounded-lg bg-amber-50 border border-amber-200 px-4 py-3 text-sm text-amber-800">
            No active jobs available.{' '}
            <Link to="/jobs/new" className="font-semibold underline">
              Create a job
            </Link>{' '}
            first before uploading resumes.
          </div>
        )}
      </div>

      {saveSuccess && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 flex items-center gap-3 text-sm text-emerald-800">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
          <div>
            Saved application for <span className="font-semibold">{saveSuccess.candidate?.full_name}</span>{' '}
            ({saveSuccess.candidate?.email}) under <span className="font-semibold">{saveSuccess.job_title}</span>{' '}
            (source: <code className="text-xs bg-emerald-100 px-1.5 py-0.5 rounded">recruiter_upload</code>).
          </div>
        </div>
      )}

      {mode === 'single' && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 hover:bg-slate-100 px-6 py-8 cursor-pointer transition-colors">
            <Upload className="w-7 h-7 text-indigo-600 mb-2" />
            <span className="text-sm font-medium text-slate-800">
              {parseSingleMutation.isPending
                ? 'Extracting resume details...'
                : parsedSingle
                ? `Loaded: ${parsedSingle.original_filename} (click to upload another)`
                : 'Click to upload a PDF or DOCX resume'}
            </span>
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={handleSingleFile}
              disabled={parseSingleMutation.isPending}
              className="hidden"
            />
          </label>

          {singleError && !parsedSingle && (
            <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
              {singleError}
            </div>
          )}

          {parsedSingle && (
            <div className="pt-4 border-t border-slate-200 space-y-4">
              <h2 className="text-base font-semibold text-slate-900">
                Review &amp; Correct Extracted Candidate Details
              </h2>
              <CandidateReviewForm
                key={parsedSingle.resume_id}
                initialData={parsedSingle.extracted_data}
                uncertainFields={parsedSingle.extracted_data?.uncertain_fields || []}
                isSubmitting={saveManualMutation.isPending}
                submitError={singleError}
                onSubmit={(reviewed) =>
                  saveManualMutation.mutate({
                    ...reviewed,
                    job_id: selectedJobId,
                    resume_id: parsedSingle.resume_id,
                  })
                }
              />
            </div>
          )}
        </div>
      )}

      {mode === 'bulk' && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-5">
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 hover:bg-slate-100 px-6 py-8 cursor-pointer transition-colors">
            <Files className="w-7 h-7 text-indigo-600 mb-2" />
            <span className="text-sm font-medium text-slate-800">
              {bulkUploadMutation.isPending
                ? 'Validating and processing resumes...'
                : 'Select multiple PDF or DOCX resumes to process'}
            </span>
            <input
              type="file"
              multiple
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={handleBulkFiles}
              disabled={bulkUploadMutation.isPending}
              className="hidden"
            />
          </label>

          {bulkError && (
            <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
              {bulkError}
            </div>
          )}

          {bulkResult && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3">
                  <div className="text-xs text-emerald-700">Created</div>
                  <div className="text-xl font-bold text-emerald-900">{bulkResult.created_count}</div>
                </div>
                <div className="rounded-lg bg-amber-50 border border-amber-200 p-3">
                  <div className="text-xs text-amber-700">Needs Review</div>
                  <div className="text-xl font-bold text-amber-900">
                    {bulkResult.needs_review_count}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                  <div className="text-xs text-slate-600">Duplicates</div>
                  <div className="text-xl font-bold text-slate-900">
                    {bulkResult.duplicate_count}
                  </div>
                </div>
                <div className="rounded-lg bg-rose-50 border border-rose-200 p-3">
                  <div className="text-xs text-rose-700">Failed</div>
                  <div className="text-xl font-bold text-rose-900">{bulkResult.failed_count}</div>
                </div>
              </div>

              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-left border-collapse text-sm">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase text-slate-500">
                      <th className="py-2.5 px-4">File</th>
                      <th className="py-2.5 px-4">Status</th>
                      <th className="py-2.5 px-4">Details</th>
                      <th className="py-2.5 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {bulkResult.results.map((item, idx) => (
                      <tr key={`${item.filename}-${idx}`}>
                        <td className="py-3 px-4 font-medium text-slate-900">{item.filename}</td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                              BATCH_STATUS_BADGE[item.status] || BATCH_STATUS_BADGE.failed
                            }`}
                          >
                            {item.status.replace('_', ' ')}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-xs text-slate-600">
                          {item.error ||
                            `${item.extracted_data?.full_name || ''} (${
                              item.extracted_data?.email || ''
                            })`}
                        </td>
                        <td className="py-3 px-4 text-right">
                          {item.status === 'needs_review' && (
                            <button
                              type="button"
                              onClick={() => {
                                setSingleError('');
                                setReviewingBulkItem(item);
                              }}
                              className="px-3 py-1 rounded bg-indigo-600 text-xs font-medium text-white hover:bg-indigo-700"
                            >
                              Complete &amp; Save
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {reviewingBulkItem && (
            <div className="pt-4 border-t border-slate-200 space-y-4">
              <h3 className="text-base font-semibold text-slate-900">
                Complete Missing Details: {reviewingBulkItem.filename}
              </h3>
              <CandidateReviewForm
                key={reviewingBulkItem.resume_id}
                initialData={reviewingBulkItem.extracted_data}
                uncertainFields={reviewingBulkItem.extracted_data?.uncertain_fields || []}
                isSubmitting={saveManualMutation.isPending}
                submitError={singleError}
                onCancel={() => setReviewingBulkItem(null)}
                onSubmit={(reviewed) =>
                  saveManualMutation.mutate({
                    ...reviewed,
                    job_id: selectedJobId,
                    resume_id: reviewingBulkItem.resume_id,
                  })
                }
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
