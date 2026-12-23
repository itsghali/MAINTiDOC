import type { VerifiedEvidence } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';

interface CitationBadgeProps {
  evidence: VerifiedEvidence;
  excerptOverride?: string | null;
}

export function CitationBadge({ evidence, excerptOverride }: CitationBadgeProps) {
  const openCitation = useUiContextStore((s) => s.openCitation);
  const activeCitation = useUiContextStore((s) => s.activeCitation);
  const isSelected =
    activeCitation?.evidenceId === evidence.evidence_id &&
    activeCitation?.sourceSha256 === evidence.source_sha256 &&
    activeCitation?.page === evidence.page;

  const label =
    t('citations.badge_label', { evidenceId: evidence.evidence_id, page: evidence.page }) +
    (evidence.kind === 'visual' ? t('citations.badge_visual_suffix') : '');

  return (
    <button
      type="button"
      className={isSelected ? 'evidence-btn touch-target is-selected' : 'evidence-btn touch-target'}
      aria-pressed={isSelected}
      onClick={() =>
        openCitation({
          documentId: evidence.document_id,
          sourceSha256: evidence.source_sha256,
          evidenceId: evidence.evidence_id,
          page: evidence.page,
          kind: evidence.kind,
          excerpt: excerptOverride ?? evidence.text ?? null,
          elementId: evidence.element_id ?? evidence.evidence_id,
          bbox: evidence.bbox ?? null,
          pageWidth: evidence.page_width ?? null,
          pageHeight: evidence.page_height ?? null,
        })
      }
    >
      {label}
    </button>
  );
}
