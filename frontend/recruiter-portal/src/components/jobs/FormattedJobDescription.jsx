import DOMPurify from 'dompurify';

const HAS_HTML_TAG = /<[a-z][\s\S]*>/i;

export default function FormattedJobDescription({ description = '' }) {
  if (!HAS_HTML_TAG.test(description)) {
    return (
      <div className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">
        {description}
      </div>
    );
  }

  const sanitizedHtml = DOMPurify.sanitize(description, {
    ALLOWED_TAGS: [
      'p',
      'br',
      'strong',
      'b',
      'em',
      'i',
      'u',
      'h2',
      'h3',
      'ul',
      'ol',
      'li',
      'blockquote',
    ],
    ALLOWED_ATTR: [],
  });

  return (
    <div
      className="text-sm text-slate-700 leading-relaxed [&_h2]:text-lg [&_h2]:font-bold [&_h2]:text-slate-900 [&_h2]:mt-4 [&_h2]:mb-2 [&_h3]:text-base [&_h3]:font-semibold [&_h3]:text-slate-900 [&_h3]:mt-3 [&_h3]:mb-1.5 [&_p]:mb-2.5 [&_strong]:font-semibold [&_strong]:text-slate-900 [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:mb-3 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:mb-3 [&_li]:mb-1"
      dangerouslySetInnerHTML={{ __html: sanitizedHtml }}
    />
  );
}
