import { Link, useLocation, useParams } from 'react-router-dom';
import { Briefcase, CheckCircle2 } from 'lucide-react';

export default function ApplicationSuccessPage() {
  const { jobId } = useParams();
  const location = useLocation();
  const confirmation = location.state?.confirmation;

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

      <main className="max-w-2xl mx-auto px-6 py-14">
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center shadow-sm space-y-5">
          <div className="w-12 h-12 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-7 h-7" />
          </div>

          <h1 className="text-2xl font-bold text-slate-900">Application Submitted</h1>
          <p className="text-sm text-slate-600">
            {confirmation?.message ||
              'Thank you! Your application has been received by the recruitment team.'}
          </p>

          {confirmation && (
            <div className="bg-slate-50 rounded-xl border border-slate-200 p-4 text-left text-sm space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-500">Reference Code</span>
                <span className="font-semibold text-slate-900">{confirmation.reference_code}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Position</span>
                <span className="font-medium text-slate-900">{confirmation.job_title}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Submitted At</span>
                <span className="text-slate-700">
                  {new Date(confirmation.submitted_at).toLocaleString()}
                </span>
              </div>
            </div>
          )}

          <div className="flex justify-center gap-3 pt-2">
            <Link
              to="/"
              className="px-5 py-2.5 rounded-lg bg-indigo-600 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Browse More Jobs
            </Link>
            <Link
              to={`/jobs/${jobId}`}
              className="px-5 py-2.5 rounded-lg border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              View Job
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
