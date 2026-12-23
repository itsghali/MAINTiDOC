import { useEffect, useRef, useState } from 'react';
import { ApiClientError, type MaintidocApiClient, type TicketDraftPreview } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { Loading, Notice, isAborted, toProblem, type Problem } from '../../../shared/ui';
import type { TicketFlow } from '../../auth';
import { ConfirmTicketDialog, type OpenTickets } from './ConfirmTicketDialog';

interface TicketCardProps {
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

export function TicketCard(props: TicketCardProps) {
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
      wasConfirmingRef.current = false;
      reviewRef.current?.focus();
    }
  }, [confirming, busy]);

  useEffect(() => {
    if (!answerVisible) setConfirming(false);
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
    if (approval && (status === 0 || status === 401 || status === 429 || status >= 500 || code === 'DRAFT_BUSY')) {
      return;
    }
    if (isAborted(error) || status === 401) return;
    let shown = toProblem(error);
    if (status === 403 || status === 404) {
      onFlow(turnId, null);
      if (status === 403) props.onDenied(turnId);
      if (status === 403) shown = { ...shown, message: t('tickets.error.source_refused') };
      if (approval) shown = { ...shown, message: `${shown.message} ${t('tickets.error.check_tickets')}` };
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
    run(t('tickets.busy.preparing'), async () => {
      accept(await api.createTicketDraft({ equipment_id: equipmentId, source_turn_id: turnId }), false);
    });

  const remove = (draftId: string) =>
    api.revokeTicketDraft(draftId).catch((error: unknown) => {
      if (error instanceof ApiClientError && error.code === 'DRAFT_CONFLICT') {
        throw new ApiClientError(t('tickets.error.approved_elsewhere'), 409, 'ALREADY_APPROVED');
      }
      throw error;
    });

  const changeEquipment = (current: TicketDraftPreview, equipment: string) =>
    run(t('tickets.busy.changing_equipment'), async () => {
      let next = await api.createTicketDraft({ equipment_id: equipment, source_turn_id: turnId });
      try {
        await remove(current.draft_id);
      } catch (error) {
        await api.revokeTicketDraft(next.draft_id).catch(() => undefined);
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
    run(t('tickets.busy.refreshing'), async () => {
      const next = await save(current);
      checkOpenTickets(next.ticket.equipment_id);
      setConfirming(true);
    });

  const approve = (displayed: TicketDraftPreview) =>
    run(
      t('tickets.busy.approving'),
      async () => {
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
    run(t('tickets.busy.discarding'), async () => {
      await remove(current.draft_id);
      onFlow(turnId, null);
    });

  if (receipt) {
    return (
      <div
        className="ticket-card ticket-created"
        ref={receiptRef}
        tabIndex={-1}
        role="status"
        data-testid="ticket-receipt"
      >
        <h3>{t('tickets.receipt_heading')}</h3>
        <p>
          <strong data-testid="ticket-id">{receipt.ticket.ticket_id}</strong> — {receipt.equipment_id}
        </p>
        <p>{receipt.replayed ? t('tickets.receipt_replayed') : t('tickets.receipt_created')}</p>
      </div>
    );
  }
  if (!answerVisible || !(proposable || preview)) return problem && <Notice problem={problem} />;

  if (!preview) {
    return (
      <div className="ticket-card" data-testid="ticket-proposal">
        <label htmlFor={`ticket-equipment-${turnId}`}>{t('tickets.proposal_equipment_label')}</label>
        <select
          id={`ticket-equipment-${turnId}`}
          value={creatable.includes(equipmentId) ? equipmentId : ''}
          disabled={busy !== null}
          onChange={(event) => event.target.value && onEquipment(event.target.value)}
        >
          <option value="">{t('tickets.proposal_choose_equipment')}</option>
          {creatable.map((id) => (
            <option key={id}>{id}</option>
          ))}
        </select>
        <div className="composer-actions">
          <button
            type="button"
            className="touch-target"
            disabled={busy !== null || !creatable.includes(equipmentId)}
            onClick={() => void propose()}
          >
            {t('tickets.propose_btn')}
          </button>
        </div>
        {busy && <Loading>{busy}</Loading>}
        {problem && <Notice problem={problem} />}
      </div>
    );
  }

  return (
    <div className="ticket-card" data-testid="ticket-draft">
      <h3>{t('tickets.draft_heading')}</h3>
      <fieldset disabled={busy !== null}>
        <legend className="conversation-item-meta">
          {t('tickets.draft_legend_prefix')}{' '}
          <span data-testid="draft-revision">
            {t('tickets.draft_revision', { revision: preview.revision })}
          </span>{' '}
          — {uncertain ? t('tickets.draft_state_uncertain') : t('tickets.draft_state_not_created')}
        </legend>
        <label htmlFor={`draft-equipment-${turnId}`}>{t('tickets.field_equipment')}</label>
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
        <label htmlFor={`draft-title-${turnId}`}>{t('tickets.field_title')}</label>
        <input
          id={`draft-title-${turnId}`}
          maxLength={250}
          value={title}
          disabled={uncertain}
          onChange={(event) => write({ title: event.target.value, description })}
        />
        <label htmlFor={`draft-description-${turnId}`}>{t('tickets.field_description')}</label>
        <textarea
          id={`draft-description-${turnId}`}
          maxLength={4000}
          value={description}
          disabled={uncertain}
          onChange={(event) => write({ title, description: event.target.value })}
        />
        {(edited || flow?.changed) && (
          <p className="notice notice-warn" role="status" data-testid="revalidation">
            {t('tickets.revalidation_required')}
          </p>
        )}
        <div className="composer-actions">
          <button
            ref={reviewRef}
            type="button"
            className="touch-target"
            disabled={blank}
            onClick={() => void review(preview)}
          >
            {t('tickets.review_and_approve')}
          </button>
          {edited && (
            <button
              type="button"
              className="button-secondary touch-target"
              disabled={blank}
              onClick={() => void run(t('tickets.busy.refreshing'), async () => void (await save(preview)))}
            >
              {t('tickets.refresh_preview')}
            </button>
          )}
          {!uncertain && (
            <button
              type="button"
              className="button-secondary touch-target"
              onClick={() => void discard(preview)}
            >
              {t('tickets.discard_draft')}
            </button>
          )}
        </div>
      </fieldset>
      {busy && !confirming && <Loading>{busy}</Loading>}
      {problem && <Notice problem={problem} />}
      {uncertain && busy === null && (
        <Notice problem={{ kind: 'unavailable', message: t('tickets.error.uncertain') }} />
      )}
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
