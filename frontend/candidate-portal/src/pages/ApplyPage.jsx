import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { ArrowLeft, Briefcase, CheckCircle2, FileText, Upload } from 'lucide-react';
import { publicJobsApi } from '../services/publicJobsApi';
import { applicationsApi } from '../services/applicationsApi';
import ResumeReviewForm from '../components/application/ResumeReviewForm';

export default function ApplyPage() {
  const { jobId } = useParams();
  const navigate = useNavigate();

  const [parsedResult, setParsedResult] = useState(null);
  const [uploadError, setUploadError] = useState('');
  const [submitError, setSubmitError] = useState('');

  const { data: job, isLoading: loadingJob, isError: jobError } = useQuery({
    queryKey: ['public', 'jobs', jobId],
    queryFn: () => publicJobsApi.get(jobId),
  });

  const parseMutation = useMutation({
    mutationFn: (file) => applicationsApi.parseResume(file, jobId),
    onSuccess: (data) => {
      setUploadError('');
      setParsedResult(data);
    },
    onError: (err) => {
      setUploadError(err.message || 'Could not parse the uploaded resume.');
    },
  });

  const submitMutation = useMutation({
    mutationFn: (payload) => applicationsApi.submitApplication(jobId, payload),
    onSuccess: (confirmation) => {
      setSubmitError('');
      navigate(`/jobs/${jobId}/apply/success`, {
        replace: true,
        state: { confirmation },
      });
    },
    onError: (err) => {
      setSubmitError(err.message || 'Could not submit application.');
    },
  });

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadError('');
    parseMutation.mutate(file);
  };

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

      <main className="max-w-4xl mx-auto px-6 py-8 space-y-6">
        <Link
          to={`/jobs/${jobId}`}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Job Details</span>
        </Link>

        {loadingJob ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-sm text-slate-600">
            Loading job information...
          </div>
        ) : jobError || !job ? (
          <div className="bg-white rounded-xl border border-rose-200 p-6 text-sm text-rose-700">
            This position is unavailable or no longer accepting applications.
          </div>
        ) : (
          <>
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
              <div className="text-xs font-medium uppercase tracking-wider text-indigo-600">
                Applying for
              </div>
              <h1 className="text-2xl font-bold text-slate-900 mt-1">{job.title}</h1>
              <p className="text-sm text-slate-600 mt-1">
                {job.organization_name}
                {job.location ? ` · ${job.location}` : ''}
              </p>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    Step 1: Upload Resume (PDF or DOCX)
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    We extract your resume details to pre-fill the form. Uploading does not submit
                    your application automatically.
                  </p>
                </div>
                {parsedResult && (
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Extracted
                  </span>
                )}
              </div>

              <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 hover:bg-slate-100 px-6 py-8 cursor-pointer transition-colors">
                <Upload className="w-7 h-7 text-indigo-600 mb-2" />
                <span className="text-sm font-medium text-slate-800">
                  {parseMutation.isPending
                    ? 'Validating and extracting resume...'
                    : parsedResult
                    ? `Uploaded: ${parsedResult.original_filename} (click to replace)`
                    : 'Click to upload a PDF or DOCX resume (max 5 MB)'}
                </span>
                <input
                  type="file"
                  accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  onChange={handleFileChange}
                  disabled={parseMutation.isPending}
                  className="hidden"
                />
              </label>

              {uploadError && (
                <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
                  {uploadError}
                </div>
              )}
            </div>

            {parsedResult && (
              <div className="space-y-4">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                  <FileText className="w-4 h-4 text-indigo-600" />
                  <span>Step 2: Review &amp; Confirm Extracted Details</span>
                </div>

                <ResumeReviewForm
                  key={parsedResult.resume_id}
                  initialData={parsedResult.extracted_data}
                  uncertainFields={parsedResult.extracted_data?.uncertain_fields || []}
                  isSubmitting={submitMutation.isPending}
                  submitError={submitError}
                  onSubmit={(reviewed) =>
                    submitMutation.mutate({
                      ...reviewed,
                      resume_id: parsedResult.resume_id,
                    })
                  }
                />
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
