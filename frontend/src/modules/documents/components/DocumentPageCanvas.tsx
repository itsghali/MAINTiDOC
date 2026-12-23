import { useEffect, useState } from 'react';
import { t } from '../../../shared/i18n';
import { AccessDeniedCard } from '../../../shared/ui';

export type ZoomLevel = 100 | 125 | 150 | 200;

interface DocumentPageCanvasProps {
  imageUrl: string;
  documentLabel: string;
  page: number;
  zoom: ZoomLevel;
  bbox?: [number, number, number, number] | null;
  pageWidth?: number | null;
  pageHeight?: number | null;
}

/**
 * Converts a backend bbox [x0, y0, x1, y1] (either normalized 0..1 or page coordinates)
 * into SVG viewBox 0..1000 coordinates without any inline CSS styles (WEB_CSP safe).
 */
function normalizeBbox(
  bbox: [number, number, number, number],
  pageWidth?: number | null,
  pageHeight?: number | null
): { x: number; y: number; width: number; height: number } | null {
  const [x0, y0, x1, y1] = bbox;
  if ([x0, y0, x1, y1].some((v) => !Number.isFinite(v))) return null;
  const maxVal = Math.max(x0, y0, x1, y1);
  let nx0: number;
  let ny0: number;
  let nx1: number;
  let ny1: number;

  if (maxVal <= 1) {
    nx0 = x0 * 1000;
    ny0 = y0 * 1000;
    nx1 = x1 * 1000;
    ny1 = y1 * 1000;
  } else if (pageWidth && pageHeight && pageWidth > 0 && pageHeight > 0) {
    nx0 = (x0 / pageWidth) * 1000;
    ny0 = (y0 / pageHeight) * 1000;
    nx1 = (x1 / pageWidth) * 1000;
    ny1 = (y1 / pageHeight) * 1000;
  } else if (maxVal <= 1000) {
    nx0 = x0;
    ny0 = y0;
    nx1 = x1;
    ny1 = y1;
  } else {
    return null;
  }

  const x = Math.max(0, Math.min(1000, Math.min(nx0, nx1)));
  const y = Math.max(0, Math.min(1000, Math.min(ny0, ny1)));
  const width = Math.max(1, Math.min(1000 - x, Math.abs(nx1 - nx0)));
  const height = Math.max(1, Math.min(1000 - y, Math.abs(ny1 - ny0)));
  return { x, y, width, height };
}

export function DocumentPageCanvas({
  imageUrl,
  documentLabel,
  page,
  zoom,
  bbox,
  pageWidth,
  pageHeight,
}: DocumentPageCanvasProps) {
  const [loadFailed, setLoadFailed] = useState(false);

  useEffect(() => {
    setLoadFailed(false);
  }, [imageUrl]);

  const rect = bbox ? normalizeBbox(bbox, pageWidth, pageHeight) : null;

  if (loadFailed) {
    return <AccessDeniedCard message={t('documents.viewer_page_error')} />;
  }

  return (
    <div
      className="doc-canvas-viewport"
      role="region"
      aria-label={t('documents.viewer_heading')}
      tabIndex={0}
      data-testid="document-page-canvas"
    >
      <div className={`doc-canvas-stage doc-zoom-${zoom}`}>
        <img
          src={imageUrl}
          alt={t('citations.thumbnail_alt', { page, documentId: documentLabel })}
          className="doc-canvas-img"
          onError={() => setLoadFailed(true)}
        />
        {rect && (
          <svg
            className="doc-bbox-overlay"
            viewBox="0 0 1000 1000"
            preserveAspectRatio="none"
            aria-label={t('documents.viewer_bbox_note')}
            data-testid="document-bbox-overlay"
          >
            <rect
              className="doc-bbox-rect"
              x={rect.x}
              y={rect.y}
              width={rect.width}
              height={rect.height}
            />
          </svg>
        )}
      </div>
    </div>
  );
}
