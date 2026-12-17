const CATEGORY_STYLES = {
  shortlisted: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  needs_review: 'bg-amber-50 text-amber-700 border-amber-200',
  not_matched: 'bg-rose-50 text-rose-700 border-rose-200',
};

const CATEGORY_LABELS = {
  shortlisted: 'Shortlisted / Meets Criteria',
  needs_review: 'Needs Review',
  not_matched: 'Not Matched',
};

const CRITERION_STYLES = {
  matched: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  missing_info: 'bg-amber-50 text-amber-700 border-amber-200',
  not_matched: 'bg-rose-50 text-rose-700 border-rose-200',
  not_applicable: 'bg-slate-100 text-slate-600 border-slate-200',
};

export const APPLICATION_STATUSES = [
  { value: 'application_received', label: 'Application Received' },
  { value: 'under_review', label: 'Under Review' },
  { value: 'shortlisted', label: 'Shortlisted' },
  { value: 'interview', label: 'Interview' },
  { value: 'selected', label: 'Selected' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'withdrawn', label: 'Withdrawn' },
];

export function formatAppStatus(status) {
  return APPLICATION_STATUSES.find((s) => s.value === status)?.label || status;
}

export function EvaluationCategoryBadge({ category }) {
  if (!category) return null;
  const style = CATEGORY_STYLES[category] || CATEGORY_STYLES.needs_review;
  const label = CATEGORY_LABELS[category] || category;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}>
      {label}
    </span>
  );
}

export function CriterionStatusBadge({ status }) {
  const style = CRITERION_STYLES[status] || CRITERION_STYLES.not_applicable;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium border capitalize ${style}`}>
      {status.replace('_', ' ')}
    </span>
  );
}
