import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ApiClientError, queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { AccessDeniedCard, Loading, Notice, toProblem } from '../../../shared/ui';
import { useAuth } from '../../auth';

export function DocumentsCatalogPage() {
  const { api, session } = useAuth();
  const [filter, setFilter] = useState('');

  const docsQuery = useQuery({
    queryKey: queryKeys.documents,
    queryFn: () => api.listDocuments(),
    enabled: Boolean(session),
  });

  const filtered = useMemo(() => {
    const items = docsQuery.data ?? [];
    const term = filter.trim().toLowerCase();
    if (!term) return items;
    return items.filter(
      (doc) =>
        doc.name.toLowerCase().includes(term) || doc.source_sha256.toLowerCase().includes(term)
    );
  }, [docsQuery.data, filter]);

  return (
    <section className="panel" aria-labelledby="documents-catalog-heading" data-testid="documents-catalog">
      <h1 id="documents-catalog-heading" className="page-title">
        {t('documents.catalog_heading')}
      </h1>
      <p>{t('documents.catalog_subtitle')}</p>

      <div className="catalog-filter">
        <label htmlFor="doc-filter-input">{t('documents.search_label')}</label>
        <input
          id="doc-filter-input"
          type="search"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder={t('documents.search_placeholder')}
        />
      </div>

      {docsQuery.isLoading && <Loading>{t('progress.stage.retrieving')}</Loading>}

      {docsQuery.isError &&
        (docsQuery.error instanceof ApiClientError && docsQuery.error.status === 403 ? (
          <AccessDeniedCard />
        ) : (
          <Notice problem={toProblem(docsQuery.error)} />
        ))}

      {!docsQuery.isLoading && !docsQuery.isError && filtered.length === 0 && (
        <p>{filter.trim() ? t('documents.empty_filter') : t('documents.empty')}</p>
      )}

      {!docsQuery.isError && filtered.length > 0 && (
        <ul className="catalog-grid">
          {filtered.map((doc) => (
            <li key={doc.source_sha256} className="catalog-card">
              <div className="catalog-card-info">
                <strong>{doc.name}</strong>
                <span className="conversation-item-meta">{doc.source_sha256.slice(0, 12)}</span>
              </div>
              <div className="catalog-card-actions">
                <Link
                  className="button touch-target"
                  to={`/app/documents/${encodeURIComponent(doc.source_sha256)}?page=1`}
                >
                  {t('documents.open_viewer')}
                </Link>
                <a
                  className="button button-secondary touch-target"
                  href={api.documentPdfUrl(doc.source_sha256)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t('documents.open_pdf')}
                </a>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
