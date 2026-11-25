import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useTranslation } from '@investiq/i18n';
import { ltr } from '../../lib/format';
import { buttonClasses } from './Button';

/** The page numbers to show: always the first and last, and the current one with its neighbours. */
const pagesToShow = (page: number, count: number): (number | 'gap')[] => {
  const wanted = new Set([1, count, page - 1, page, page + 1]);
  const pages = [...wanted].filter((n) => n >= 1 && n <= count).sort((a, b) => a - b);
  return pages.flatMap((n, i) => (i > 0 && n - pages[i - 1] > 1 ? ['gap' as const, n] : [n]));
};

/**
 * Previous / numbered pages / next, with "21-40 of 95" for screen readers and sighted users.
 * Arrows flip in right-to-left (Urdu) layouts; page numbers stay Western digits (Design.md §23).
 */
export const Pagination = ({
  page,
  count,
  from,
  to,
  total,
  onChange,
}: {
  page: number;
  count: number;
  from: number;
  to: number;
  total: number;
  onChange: (page: number) => void;
}) => {
  const { t } = useTranslation();
  if (count <= 1) return null;
  const arrow = `${buttonClasses('ghost')} min-w-10 px-2`;
  return (
    <nav
      aria-label={t('common.pagination.label')}
      className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-4 py-2"
    >
      <p className="text-xs text-muted tabular-nums">
        {t('common.pagination.status', { from: ltr(String(from)), to: ltr(String(to)), total })}
      </p>
      <ul className="flex flex-wrap items-center gap-2">
        <li>
          <button
            type="button"
            className={arrow}
            disabled={page <= 1}
            onClick={() => onChange(page - 1)}
            aria-label={t('common.pagination.previous')}
          >
            <ChevronLeft className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
          </button>
        </li>
        {pagesToShow(page, count).map((n, i) =>
          n === 'gap' ? (
            <li key={`gap-${i}`} aria-hidden="true" className="px-2 text-muted">
              …
            </li>
          ) : (
            <li key={n}>
              <button
                type="button"
                className={`${buttonClasses(n === page ? 'primary' : 'ghost')} min-w-10 px-2 tabular-nums`}
                aria-current={n === page ? 'page' : undefined}
                aria-label={t('common.pagination.page', { page: n })}
                onClick={() => onChange(n)}
              >
                {n}
              </button>
            </li>
          ),
        )}
        <li>
          <button
            type="button"
            className={arrow}
            disabled={page >= count}
            onClick={() => onChange(page + 1)}
            aria-label={t('common.pagination.next')}
          >
            <ChevronRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
          </button>
        </li>
      </ul>
    </nav>
  );
};
