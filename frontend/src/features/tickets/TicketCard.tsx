import { useEffect, useRef, useState } from 'react';
import { ApiClientError, type MaintidocApiClient } from '../../shared/api/client';
import type { TicketCreationResult, TicketDraftPreview } from '../../shared/api/types';
import { ConfirmTicketDialog, type OpenTickets } from './ConfirmTicketDialog';
import { Loading, Notice, isAborted, toProblem, type Problem } from './Notice';

/** Kept in memory by the application, never in browser storage. */
export interface TicketFlow {
  preview: TicketDraftPreview;
  receipt?: TicketCreationResult;
  /** Unsaved fields. */
  texts?: { title: string; description: string };
  /** The content differs from the first server draft. */
  changed?: boolean;
  /** An approval was sent and its result is unknown: only the same approval may be sent again. */
  uncertain?: boolean;
}

interface Props {
  api: MaintidocApiClient;
  turnId: string;
  /** The verified answer is displayed: a draft repeats its statements, so it is shown under the same condition. */
  answerVisible: boolean;
  /** The answer holds verified statements from which the server can build a draft. */
  proposable: boolean;
  creatable: string[];
  equipmentId: string;
  onEquipment: (equipmentId: string) => void;
  flow: TicketFlow | undefined;
  onFlow: (turnId: string, flow: TicketFlow | null) => void;
  onCreated: () => void;
  /** Ask the server again whether the source answer may still be displayed. */
  onDenied: (turnId: string) => void;
}

const UNCERTAIN =
  'Le résultat est incertain : le ticket a peut-être été créé. ' +
  'Approuvez de nouveau ce même brouillon, sans le modifier : aucun doublon ne sera créé.';
const SOURCE_REFUSED =
  'La réponse source a expiré ou vos droits ont changé. Posez de nouveau la question pour proposer un ticket.';
const CHECK_TICKETS =
  'Le ticket a peut-être déjà été créé : vérifiez les tickets ouverts de l’équipement avant d’en proposer un autre.';
const APPROVED_ELSEWHERE = 'Ce brouillon est déjà approuvé ou fermé. ' + CHECK_TICKETS;

export function TicketCard(props: Props) {
  const { api, turnId, answerVisible, proposable, creatable, equipmentId, onEquipment, flow, onFlow } = props;
  const preview = flow?.preview;
  const title = flow?.texts?.title ?? preview?.ticket.title ?? '';
  const description = flow?.texts?.description ?? preview?.ticket.description ?? '';
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [approving, setApproving] = useState(false);
  const [openTickets, setOpenTickets] = useState<OpenTickets>(null);
  const checkRef = useRef(0);
  const receiptRef = useRef<HTMLDivElement | null>(null);
  const announceRef = useRef(false);
  const reviewRef = useRef<HTMLButtonElement | null>(null);
  const wasConfirmingRef = useRef(false);
  const receipt = flow?.receipt;
  const uncertain = Boolean(flow?.uncertain);

  useEffect(() => {
    if (receipt && announceRef.current) {
      announceRef.current = false;
      receiptRef.current?.focus();
    }
  }, [receipt]);

  useEffect(() => {
    if (confirming) {
      wasConfirmingRef.current = true;
    } else if (wasConfirmingRef.current && busy === null) {
      // The button was disabled while the dialog opened, so the browser cannot give the focus back itself.
      wasConfirmingRef.current = false;
      reviewRef.current?.focus();
    }
  }, [confirming, busy]);

  useEffect(() => {
    if (!answerVisible) setConfirming(false); // A dialog must not come back by itself with the answer.
  }, [answerVisible]);

  const accept = (next: TicketDraftPreview, changed: boolean) => onFlow(turnId, { preview: next, changed });

  const write = (texts: { title: string; description: string }) => flow && onFlow(turnId, { ...flow, texts });

  const checkOpenTickets = (equipment: string) => {
    const check = ++checkRef.current;
    setOpenTickets(null);
    api
      .listOpenTickets(equipment)
      .then((result) => check === checkRef.current && setOpenTickets(result.tickets))
      .catch(() => check === checkRef.current && setOpenTickets('failed'));
  };

  const fail = async (error: unknown, approval: boolean) => {
    const status = error instanceof ApiClientError ? error.status : 0;
    const code = error instanceof ApiClientError ? error.code : null;
    // Only a definite refusal ends the doubt about an approval already sent.
    if (approval && (status === 0 || status === 401 || status === 429 || status >= 500 || code === 'DRAFT_BUSY')) return;
    if (isAborted(error) || status === 401) return;
    let shown = toProblem(error);
    if (status === 403 || status === 404) {
      onFlow(turnId, null);
      if (status === 403) props.onDenied(turnId);
      if (status === 403) shown = { ...shown, message: SOURCE_REFUSED };
      if (approval) shown = { ...shown, message: `${shown.message} ${CHECK_TICKETS}` };
    } else if (preview && ['DRAFT_CONFLICT', 'APPROVAL_INVALID', 'APPROVAL_EXPIRED'].includes(code ?? '')) {
      try {
        accept(await api.getTicketDraft(preview.draft_id), true);
      } catch (refreshError) {
        return fail(refreshError, false);
      }
    } else if (approval && preview) {
      onFlow(turnId, { preview, changed: flow?.changed });
    }
    setProblem(shown);
  };

  const run = async (label: string, action: () => Promise<void>, approval = false) => {
    setBusy(label);
    setApproving(approval);
    setProblem(null);
    try {
      await action();
    } catch (error) {
      setConfirming(false);
      await fail(error, approval);
    } finally {
      setBusy(null);
      setApproving(false);
    }
  };

  const edited = Boolean(preview && (title !== preview.ticket.title || description !== preview.ticket.description));
  const blank = !title.trim() || !description.trim();

  const save = async (current: TicketDraftPreview): Promise<TicketDraftPreview> => {
    if (!edited) return current;
    const next = await api.editTicketDraft(current.draft_id, {
      expected_revision: current.revision,
      ticket: { equipment_id: current.ticket.equipment_id, title, description },
    });
    accept(next, true);
    return next;
  };

  const propose = () =>
    run('Préparation du brouillon…', async () => {
      accept(await api.createTicketDraft({ equipment_id: equipmentId, source_turn_id: turnId }), false);
    });

  const remove = (draftId: string) =>
    api.revokeTicketDraft(draftId).catch((error: unknown) => {
      if (error instanceof ApiClientError && error.code === 'DRAFT_CONFLICT') {
        throw new ApiClientError(APPROVED_ELSEWHERE, 409, 'ALREADY_APPROVED');
      }
      throw error;
    });

  const changeEquipment = (current: TicketDraftPreview, equipment: string) =>
    run('Changement d’équipement…', async () => {
      // The server binds a draft to its equipment: create the new draft, then remove the old one.
      let next = await api.createTicketDraft({ equipment_id: equipment, source_turn_id: turnId });
      try {
        await remove(current.draft_id);
      } catch (error) {
        await api.revokeTicketDraft(next.draft_id).catch(() => undefined); // Otherwise it expires on its own.
        throw error;
      }
      const texts = { title, description };
      onFlow(turnId, { preview: next, texts, changed: true });
      onEquipment(equipment);
      if (texts.title !== next.ticket.title || texts.description !== next.ticket.description) {
        next = await api.editTicketDraft(next.draft_id, {
          expected_revision: next.revision,
          ticket: { equipment_id: equipment, ...texts },
        });
        accept(next, true);
      }
    });

  const review = (current: TicketDraftPreview) =>
    run('Actualisation de l’aperçu…', async () => {
      const next = await save(current);
      checkOpenTickets(next.ticket.equipment_id);
      setConfirming(true);
    });

  const approve = (displayed: TicketDraftPreview) =>
    run(
      'Enregistrement du ticket dans la GMAO…',
      async () => {
        // Recorded before sending: whatever interrupts the page, this draft is not replaced by another.
        onFlow(turnId, { preview: displayed, changed: flow?.changed, uncertain: true });
        const result = await api.approveTicketDraft(displayed);
        announceRef.current = true;
        onFlow(turnId, { preview: displayed, receipt: result });
        setConfirming(false);
        props.onCreated();
      },
      true
    );

  const discard = (current: TicketDraftPreview) =>
    run('Suppression du brouillon…', async () => {
      await remove(current.draft_id);
      onFlow(turnId, null);
    });

  if (receipt) {
    return (
      <div className="ticket-card ticket-created" ref={receiptRef} tabIndex={-1} role="status" data-testid="ticket-receipt">
        <h3>Ticket créé</h3>
        <p>
          <strong data-testid="ticket-id">{receipt.ticket.ticket_id}</strong> — {receipt.equipment_id}
        </p>
        <p>
          {receipt.replayed
            ? 'Ce ticket existait déjà pour cette approbation : aucun doublon n’a été créé.'
            : 'Ticket fictif enregistré dans le service de démonstration.'}
        </p>
      </div>
    );
  }
  if (!answerVisible || !(proposable || preview)) return problem && <Notice problem={problem} />;

  if (!preview) {
    return (
      <div className="ticket-card" data-testid="ticket-proposal">
        <label htmlFor={`ticket-equipment-${turnId}`}>Équipement concerné par le ticket</label>
        <select
          id={`ticket-equipment-${turnId}`}
          value={creatable.includes(equipmentId) ? equipmentId : ''}
          disabled={busy !== null}
          onChange={(event) => event.target.value && onEquipment(event.target.value)}
        >
          <option value="">Choisir l’équipement…</option>
          {creatable.map((id) => (
            <option key={id}>{id}</option>
          ))}
        </select>
        <div className="composer-actions">
          <button type="button" disabled={busy !== null || !creatable.includes(equipmentId)} onClick={() => void propose()}>
            Proposer un ticket
          </button>
        </div>
        {busy && <Loading>{busy}</Loading>}
        {problem && <Notice problem={problem} />}
      </div>
    );
  }

  return (
    <div className="ticket-card" data-testid="ticket-draft">
      <h3>Proposition de ticket de maintenance</h3>
      <fieldset disabled={busy !== null}>
        <legend className="conversation-item-meta">
          Brouillon <span data-testid="draft-revision">révision {preview.revision}</span> — {uncertain ? 'résultat à confirmer' : 'rien n’est encore créé'}
        </legend>
        <label htmlFor={`draft-equipment-${turnId}`}>Équipement</label>
        <select
          id={`draft-equipment-${turnId}`}
          value={preview.ticket.equipment_id}
          disabled={uncertain}
          onChange={(event) => void changeEquipment(preview, event.target.value)}
        >
          {[...new Set([preview.ticket.equipment_id, ...creatable])].map((id) => (
            <option key={id}>{id}</option>
          ))}
        </select>
        <label htmlFor={`draft-title-${turnId}`}>Titre</label>
        <input id={`draft-title-${turnId}`} maxLength={250} value={title} disabled={uncertain} onChange={(event) => write({ title: event.target.value, description })} />
        <label htmlFor={`draft-description-${turnId}`}>Description</label>
        <textarea
          id={`draft-description-${turnId}`}
          maxLength={4000}
          value={description}
          disabled={uncertain}
          onChange={(event) => write({ title, description: event.target.value })}
        />
        {(edited || flow?.changed) && (
          <p className="notice notice-warn" role="status" data-testid="revalidation">
            Contenu modifié — nouvelle validation requise
          </p>
        )}
        <div className="composer-actions">
          <button ref={reviewRef} type="button" disabled={blank} onClick={() => void review(preview)}>
            Vérifier et approuver…
          </button>
          {edited && (
            <button
              type="button"
              className="button-secondary"
              disabled={blank}
              onClick={() => void run('Actualisation de l’aperçu…', async () => void (await save(preview)))}
            >
              Actualiser l’aperçu
            </button>
          )}
          {!uncertain && (
            <button type="button" className="button-secondary" onClick={() => void discard(preview)}>
              Annuler le brouillon
            </button>
          )}
        </div>
      </fieldset>
      {busy && !confirming && <Loading>{busy}</Loading>}
      {problem && <Notice problem={problem} />}
      {uncertain && busy === null && <Notice problem={{ kind: 'unavailable', message: UNCERTAIN }} />}
      {confirming && (
        <ConfirmTicketDialog
          preview={preview}
          openTickets={openTickets}
          submitting={approving}
          onCancel={() => setConfirming(false)}
          onApprove={() => void approve(preview)}
        />
      )}
    </div>
  );
}
