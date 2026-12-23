import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { SafeMarkdown } from '../../../shared/ui';
import { useAuth } from '../../auth';

interface CitationPanelProps {
  onBeforeNavigate?: () => void;
}

export function CitationPanel({ onBeforeNavigate }: CitationPanelProps) {
  const { api } = useAuth();
  const navigate = useNavigate();
  const activeCitation = useUiContextStore((s) => s.activeCitation);
  const contextPanelOpen = useUiContextStore((s) => s.contextPanelOpen);
  const closeCitation = useUiContextStore((s) => s.closeCitation);
  const panelRef = useRef<HTMLElement | null>(null);
  const openerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (contextPanelOpen && activeCitation) {
      if (!openerRef.current && document.activeElement instanceof HTMLElement) {
        openerRef.current = document.activeElement;
      }
      const onKeyDown = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          if (document.querySelector('dialog[open]')) return;
          closeCitation();
        }
      };
      window.addEventListener('keydown', onKeyDown);
      return () => window.removeEventListener('keydown', onKeyDown);
    }
    if (openerRef.current) {
      const target = openerRef.current;
      openerRef.current = null;
      if (target.isConnected && !target.matches(':disabled')) {
        target.focus();
      }
    }
    return undefined;
  }, [activeCitation, closeCitation, contextPanelOpen]);

  if (!contextPanelOpen || !activeCitation) {
    return null;
  }

  const params = new URLSearchParams();
  params.set('page', String(activeCitation.page));
  const element = activeCitation.elementId ?? activeCitation.evidenceId;
  if (element) {
    params.set('element', element);
  }
  if (activeCitation.bbox && activeCitation.bbox.length === 4) {
    params.set('bbox', activeCitation.bbox.join(','));
  }
  const manualUrl = `/app/documents/${encodeURIComponent(activeCitation.sourceSha256)}?${params.toString()}`;

  const handleOpenInManual = () => {
    onBeforeNavigate?.();
    navigate(manualUrl, {
      state: {
        fromAssistant: true,
        citation: activeCitation,
      },
    });
  };

  return (
    <aside
      ref={panelRef}
      className="evidence-preview citation-drawer"
      aria-label={t('citations.panel_title')}
      data-testid="citation-panel"
    >
      <div className="evidence-preview-header">
        <div>
          <span className="badge">
            {activeCitation.kind === 'visual' ? t('citations.kind_visual') : t('citations.kind_text')}
          </span>
          <h2 className="citation-drawer-title">
            {t('citations.panel_header', {
              documentId: activeCitation.documentId,
              evidenceId: activeCitation.evidenceId,
              page: activeCitation.page,
            })}
          </h2>
        </div>
        <button
          type="button"
          className="button-secondary touch-target"
          onClick={closeCitation}
        >
          {t('citations.close_preview')}
        </button>
      </div>

      <div className="citation-excerpt-box">
        <h3>{t('citations.excerpt_heading')}</h3>
        {activeCitation.excerpt ? (
          <SafeMarkdown content={activeCitation.excerpt} className="claim-quote" />
        ) : (
          <p className="conversation-item-meta">{t('citations.no_excerpt')}</p>
        )}
      </div>

      <div className="citation-thumbnail-wrap">
        <img
          src={api.documentPageUrl(activeCitation.sourceSha256, activeCitation.page)}
          alt={t('citations.thumbnail_alt', {
            page: activeCitation.page,
            documentId: activeCitation.documentId,
          })}
        />
      </div>

      <div className="composer-actions">
        <button
          type="button"
          className="button touch-target"
          data-testid="open-in-manual-btn"
          onClick={handleOpenInManual}
        >
          {t('citations.open_in_manual')}
        </button>
      </div>
    </aside>
  );
}
