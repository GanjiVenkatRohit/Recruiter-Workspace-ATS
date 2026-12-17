const STATUS_STYLES = {
  draft: 'bg-amber-50 text-amber-700 border-amber-200',
  published: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  closed: 'bg-rose-50 text-rose-700 border-rose-200',
  archived: 'bg-slate-100 text-slate-600 border-slate-200',
};

const EMPLOYMENT_LABELS = {
  full_time: 'Full-time',
  part_time: 'Part-time',
  contract: 'Contract',
  internship: 'Internship',
};

export function formatEmploymentType(value) {
  return EMPLOYMENT_LABELS[value] || value;
}

export function formatExperienceRange(minYears, maxYears) {
  if (minYears == null && maxYears == null) return 'Not specified';
  if (minYears != null && maxYears != null) return `${minYears}–${maxYears} yrs`;
  if (minYears != null) return `${minYears}+ yrs`;
  return `Up to ${maxYears} yrs`;
}

export default function JobStatusBadge({ status }) {
  const style = STATUS_STYLES[status] || STATUS_STYLES.draft;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border capitalize ${style}`}
    >
      {status}
    </span>
  );
}
