import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { Loading, Notice, isAborted, toProblem } from '../../../shared/ui';
import { HistoryTimeline } from '../../history';
import { useEquipmentHistoryQuery, useEquipmentTicketsQuery } from '../hooks/useEquipmentQueries';

interface EquipmentPanelProps {
  /** Equipment the user confirmed. It is never deduced from a photograph or an answer. */
  equipmentId: string;
  onConfirm: (equipmentId: string) => void;
  /** Equipment on which the user may create a ticket; null when creation is not available. */
  creatable: string[] | null;
}

export function EquipmentPanel({ equipmentId, onConfirm, creatable }: EquipmentPanelProps) {
  const queryClient = useQueryClient();
  const [input, setInput] = useState(equipmentId);

  useEffect(() => {
    setInput(equipmentId);
  }, [equipmentId]);

  const historyQuery = useEquipmentHistoryQuery(equipmentId);
  const ticketsQuery = useEquipmentTicketsQuery(equipmentId);

  const loading = Boolean(equipmentId) && (historyQuery.isFetching || ticketsQuery.isFetching);
  const rawError = historyQuery.error ?? ticketsQuery.error;
  const problem = rawError && !isAborted(rawError) ? toProblem(rawError) : null;
  const hasContext =
    Boolean(equipmentId) &&
    !problem &&
    historyQuery.data?.equipment_id === equipmentId &&
    ticketsQuery.data?.equipment_id === equipmentId;

  const tickets = ticketsQuery.data?.tickets ?? [];
  const records = historyQuery.data?.records ?? [];

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;
    onConfirm(trimmed);
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentHistory(trimmed) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentTickets(trimmed) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.ticketEquipment });
  };

  return (
    <section className="panel" aria-labelledby="equipment-heading" data-testid="equipment-panel">
      <h2 id="equipment-heading">{t('equipment.panel_heading')}</h2>
      <form className="maintenance-form" onSubmit={handleSubmit}>
        <label htmlFor="equipment-id">{t('equipment.id_label')}</label>
        <input
          id="equipment-id"
          list="equipment-options"
          maxLength={100}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={t('equipment.id_placeholder')}
        />
        <datalist id="equipment-options">
          {creatable?.map((id) => <option key={id} value={id} />)}
        </datalist>
        <div className="composer-actions">
          <button
            type="submit"
            className="button-secondary touch-target"
            disabled={loading || !input.trim()}
          >
            {t('equipment.confirm_btn')}
          </button>
        </div>
      </form>

      {loading && <Loading>{t('equipment.loading')}</Loading>}
      {problem && <Notice problem={problem} />}

      {hasContext && (
        <div data-testid="equipment-context">
          <p>
            {t('equipment.confirmed_label')} <strong>{equipmentId}</strong>
          </p>
          {tickets.length > 0 && (
            <p className="notice notice-warn" role="status">
              {tickets.length === 1
                ? t('equipment.duplicate_one')
                : t('equipment.duplicate_many', { count: tickets.length })}
            </p>
          )}
          <h3>{t('equipment.open_tickets_heading')}</h3>
          {tickets.length === 0 && <p>{t('equipment.no_open_tickets')}</p>}
          <ul className="ticket-list">
            {tickets.map((ticket) => (
              <li key={ticket.ticket_id}>
                <Link to={`/app/tickets/${encodeURIComponent(ticket.ticket_id)}`}>
                  <strong>{ticket.ticket_id}</strong>
                </Link>{' '}
                — {ticket.title}{' '}
                <span className="badge badge-warn">
                  {ticket.status === 'open'
                    ? t('tickets.status_open')
                    : t('tickets.status_in_progress')}
                </span>
              </li>
            ))}
          </ul>
          <h3>{t('equipment.history_heading')}</h3>
          <HistoryTimeline records={records} />
          <div className="composer-actions">
            <Link
              className="button button-secondary touch-target"
              to={`/app/equipment/${encodeURIComponent(equipmentId)}`}
            >
              {t('equipment.open_full_hub')}
            </Link>
          </div>
        </div>
      )}

      <p className="note">
        {creatable?.length ? t('equipment.demo_note_creatable') : t('equipment.demo_note_unavailable')}
      </p>
    </section>
  );
}
