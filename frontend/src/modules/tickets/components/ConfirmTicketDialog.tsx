import { useRef } from 'react';
import type { EquipmentTickets, TicketDraftPreview } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { Loading, ModalDialog } from '../../../shared/ui';

/** null while the check runs, 'failed' when it could not be done. */
export type OpenTickets = EquipmentTickets['tickets'] | 'failed' | null;

interface ConfirmTicketDialogProps {
  preview: TicketDraftPreview;
  openTickets: OpenTickets;
  submitting: boolean;
  onCancel: () => void;
  onApprove: () => void;
}

/** Shows the server's preview, never the form fields: what is displayed here is what is approved. */
export function ConfirmTicketDialog({
  preview,
  openTickets,
  submitting,
  onCancel,
  onApprove,
}: ConfirmTicketDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const cancelRef = useRef<HTMLButtonElement | null>(null);
  const { ticket } = preview;

  return (
    <ModalDialog
      titleId="ticket-dialog-title"
      className="ticket-dialog"
      disabled={submitting}
      onClose={onCancel}
      initialFocusRef={cancelRef}
      dialogRef={dialogRef}
    >
      <h2 id="ticket-dialog-title">{t('tickets.dialog_title')}</h2>
      <p>{t('tickets.dialog_intro')}</p>
      <div className="ticket-exact" tabIndex={0} role="group" aria-label={t('tickets.dialog_exact_label')}>
        <dl>
          <dt>{t('tickets.field_equipment')}</dt>
          <dd data-testid="exact-equipment">{ticket.equipment_id}</dd>
          <dt>{t('tickets.field_title')}</dt>
          <dd data-testid="exact-title">{ticket.title}</dd>
          <dt>{t('tickets.field_description')}</dt>
          <dd data-testid="exact-description">{ticket.description}</dd>
          <dt>{t('tickets.field_revision')}</dt>
          <dd data-testid="exact-revision">{preview.revision}</dd>
        </dl>
      </div>

      {openTickets === null && <Loading>{t('tickets.dialog_checking_open')}</Loading>}
      {openTickets === 'failed' && (
        <p className="notice notice-warn" role="status">
          {t('tickets.dialog_check_failed')}
        </p>
      )}
      {Array.isArray(openTickets) && openTickets.length > 0 && (
        <div className="notice notice-warn" role="status" data-testid="duplicate-warning">
          <strong>{t('tickets.dialog_duplicate_title')}</strong>
          <ul className="ticket-list">
            {openTickets.map((open) => (
              <li key={open.ticket_id}>
                {open.ticket_id} — {open.title}
              </li>
            ))}
          </ul>
        </div>
      )}

      {submitting && <Loading>{t('tickets.busy.approving')}</Loading>}
      <div className="composer-actions">
        <button
          ref={cancelRef}
          type="button"
          className="button-secondary touch-target"
          disabled={submitting}
          onClick={onCancel}
        >
          {t('tickets.dialog_back_to_draft')}
        </button>
        <button
          type="button"
          className="touch-target"
          disabled={submitting || openTickets === null}
          onClick={() => {
            // Both buttons are disabled during the call: keep the focus inside the dialog.
            dialogRef.current?.focus();
            onApprove();
          }}
        >
          {t('tickets.dialog_confirm_create')}
        </button>
      </div>
    </ModalDialog>
  );
}
