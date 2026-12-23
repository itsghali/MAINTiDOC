import { useLayoutEffect, useRef, type KeyboardEvent } from 'react';
import type { EquipmentTickets, TicketDraftPreview } from '../../shared/api/types';
import { Loading } from './Notice';

/** null while the check runs, 'failed' when it could not be done. */
export type OpenTickets = EquipmentTickets['tickets'] | 'failed' | null;

interface Props {
  preview: TicketDraftPreview;
  openTickets: OpenTickets;
  submitting: boolean;
  onCancel: () => void;
  onApprove: () => void;
}

/** Shows the server's preview, never the form fields: what is displayed here is what is approved. */
export function ConfirmTicketDialog({ preview, openTickets, submitting, onCancel, onApprove }: Props) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const cancelRef = useRef<HTMLButtonElement | null>(null);

  useLayoutEffect(() => {
    const dialog = dialogRef.current;
    dialog?.showModal();
    cancelRef.current?.focus();
    return () => dialog?.close();
  }, []);

  const onKeyDown = (event: KeyboardEvent<HTMLDialogElement>) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      if (!submitting) onCancel();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusable = [...event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled), [tabindex="0"]')];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    const active = document.activeElement;
    if (!first || !last) {
      event.preventDefault();
    } else if (event.shiftKey && (active === first || active === event.currentTarget)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  };

  const { ticket } = preview;
  return (
    <dialog
      ref={dialogRef}
      className="ticket-dialog"
      aria-labelledby="ticket-dialog-title"
      tabIndex={-1}
      onKeyDown={onKeyDown}
      onCancel={(event) => {
        event.preventDefault();
        if (!submitting) onCancel();
      }}
    >
      <h2 id="ticket-dialog-title">Confirmer la création du ticket</h2>
      <p>Le ticket sera créé avec ce contenu exact.</p>
      <div className="ticket-exact" tabIndex={0} role="group" aria-label="Contenu exact du ticket">
        <dl>
          <dt>Équipement</dt>
          <dd data-testid="exact-equipment">{ticket.equipment_id}</dd>
          <dt>Titre</dt>
          <dd data-testid="exact-title">{ticket.title}</dd>
          <dt>Description</dt>
          <dd data-testid="exact-description">{ticket.description}</dd>
          <dt>Révision</dt>
          <dd data-testid="exact-revision">{preview.revision}</dd>
        </dl>
      </div>

      {openTickets === null && <Loading>Vérification des tickets déjà ouverts…</Loading>}
      {openTickets === 'failed' && (
        <p className="notice notice-warn" role="status">
          Les tickets déjà ouverts n’ont pas pu être vérifiés.
        </p>
      )}
      {Array.isArray(openTickets) && openTickets.length > 0 && (
        <div className="notice notice-warn" role="status" data-testid="duplicate-warning">
          <strong>Risque de doublon : déjà ouvert sur cet équipement</strong>
          <ul className="ticket-list">
            {openTickets.map((open) => (
              <li key={open.ticket_id}>
                {open.ticket_id} — {open.title}
              </li>
            ))}
          </ul>
        </div>
      )}

      {submitting && <Loading>Enregistrement du ticket dans la GMAO…</Loading>}
      <div className="composer-actions">
        <button ref={cancelRef} type="button" className="button-secondary" disabled={submitting} onClick={onCancel}>
          Revenir au brouillon
        </button>
        <button
          type="button"
          disabled={submitting || openTickets === null}
          onClick={() => {
            // Both buttons are disabled during the call: keep the focus inside the dialog.
            dialogRef.current?.focus();
            onApprove();
          }}
        >
          Approuver et créer le ticket
        </button>
      </div>
    </dialog>
  );
}
