import { useMemo, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import type { ActiveCitationPointer } from '../../../shared/store';
import { AccessDeniedCard } from '../../../shared/ui';
import { useAuth } from '../../auth';
import { DocumentPageCanvas, type ZoomLevel } from '../components/DocumentPageCanvas';

const ZOOM_STEPS: ZoomLevel[] = [100, 125, 150, 200];

function parseBboxParam(raw: string | null): [number, number, number, number] | null {
  if (!raw) return null;
  const parts = raw.split(',').map((s) => Number(s.trim()));
  if (parts.length !== 4 || parts.some((n) => !Number.isFinite(n))) return null;
  return [parts[0], parts[1], parts[2], parts[3]];
}

interface ViewerLocationState {
  fromAssistant?: boolean;
  citation?: ActiveCitationPointer;
}

export function DocumentViewerPage() {
  const { id = '' } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { api, session } = useAuth();
  const [zoomIndex, setZoomIndex] = useState(0);

  const locationState = (location.state ?? null) as ViewerLocationState | null;
  const pageParam = Number(searchParams.get('page') ?? '1');
  const currentPage = Number.isInteger(pageParam) && pageParam >= 1 ? pageParam : 1;
  const elementParam = searchParams.get('element') ?? '';
  const bboxParam = parseBboxParam(searchParams.get('bbox')) ?? locationState?.citation?.bbox ?? null;

  const docsQuery = useQuery({
    queryKey: queryKeys.documents,
    queryFn: () => api.listDocuments(),
    enabled: Boolean(session),
  });

  const matchedDoc = useMemo(
    () => (docsQuery.data ?? []).find((d) => d.source_sha256 === id),
    [docsQuery.data, id]
  );

  const documentLabel = matchedDoc?.name ?? locationState?.citation?.documentId ?? id.slice(0, 12);
  const pageCount = matchedDoc?.page_count ?? null;

  const goToPage = (nextPage: number) => {
    const safePage = Math.max(1, pageCount ? Math.min(pageCount, nextPage) : nextPage);
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set('page', String(safePage));
    // Clear element/bbox highlight when stepping to a different page
    if (safePage !== currentPage) {
      nextParams.delete('element');
      nextParams.delete('bbox');
    }
    setSearchParams(nextParams, { replace: true });
  };

  const handleBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
    } else {
      navigate('/app/assistant');
    }
  };

  if (!id) {
    return <AccessDeniedCard message={t('documents.viewer_missing_doc')} />;
  }

  const zoom = ZOOM_STEPS[zoomIndex];

  return (
    <section className="panel" aria-labelledby="doc-viewer-heading" data-testid="document-viewer">
      <div className="viewer-toolbar">
        <div className="viewer-toolbar-left">
          <button
            type="button"
            className="button-secondary touch-target"
            data-testid="viewer-back-btn"
            onClick={handleBack}
          >
            {t('documents.viewer_back')}
          </button>
          <div>
            <h1 id="doc-viewer-heading" className="page-title viewer-title">
              {documentLabel}
            </h1>
            <div className="viewer-meta-row">
              <span className="badge" data-testid="viewer-page-badge">
                {pageCount
                  ? t('documents.viewer_page_of', { page: currentPage, total: pageCount })
                  : t('documents.viewer_page_label', { page: currentPage })}
              </span>
              {elementParam && (
                <span className="badge badge-info" data-testid="viewer-element-badge">
                  {t('documents.viewer_element_badge', { element: elementParam })}
                </span>
              )}
              {bboxParam && (
                <span className="badge badge-warn">{t('documents.viewer_bbox_note')}</span>
              )}
            </div>
          </div>
        </div>

        <div className="viewer-toolbar-controls">
          <button
            type="button"
            className="button-secondary touch-target"
            disabled={currentPage <= 1}
            onClick={() => goToPage(currentPage - 1)}
          >
            {t('documents.viewer_prev_page')}
          </button>
          <button
            type="button"
            className="button-secondary touch-target"
            disabled={pageCount !== null && currentPage >= pageCount}
            onClick={() => goToPage(currentPage + 1)}
          >
            {t('documents.viewer_next_page')}
          </button>
          <button
            type="button"
            className="button-secondary touch-target"
            disabled={zoomIndex <= 0}
            onClick={() => setZoomIndex((idx) => Math.max(0, idx - 1))}
          >
            {t('documents.viewer_zoom_out')}
          </button>
          <button
            type="button"
            className="button-secondary touch-target"
            disabled={zoomIndex === 0}
            onClick={() => setZoomIndex(0)}
          >
            {t('documents.viewer_zoom_reset')}
          </button>
          <button
            type="button"
            className="button-secondary touch-target"
            disabled={zoomIndex >= ZOOM_STEPS.length - 1}
            onClick={() => setZoomIndex((idx) => Math.min(ZOOM_STEPS.length - 1, idx + 1))}
          >
            {t('documents.viewer_zoom_in')}
          </button>
          <a
            className="button button-secondary touch-target"
            href={api.documentPdfUrl(id)}
            target="_blank"
            rel="noopener noreferrer"
          >
            {t('documents.open_pdf')}
          </a>
        </div>
      </div>

      <DocumentPageCanvas
        imageUrl={api.documentPageUrl(id, currentPage)}
        documentLabel={documentLabel}
        page={currentPage}
        zoom={zoom}
        bbox={bboxParam}
        pageWidth={locationState?.citation?.pageWidth ?? null}
        pageHeight={locationState?.citation?.pageHeight ?? null}
      />
    </section>
  );
}
