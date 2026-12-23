import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { ApiClientError, queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { AccessDeniedCard, Loading, Notice, toProblem } from '../../../shared/ui';
import { useAuth } from '../../auth';
import { HistoryTimeline } from '../../history';
import {
  useEquipmentHistoryQuery,
  useEquipmentTicketsQuery,
  useTicketEquipmentQuery,
} from '../hooks/useEquipmentQueries';

export function EquipmentPage() {
  const { id: paramId } = useParams<{ id?: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { api, session } = useAuth();
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const setSelectedEquipmentId = useUiContextStore((s) => s.setSelectedEquipmentId);

  const activeId = paramId ?? selectedEquipmentId;
  const [input, setInput] = useState(activeId);

  useEffect(() => {
    setInput(activeId);
    if (paramId && paramId !== selectedEquipmentId) {
      setSelectedEquipmentId(paramId);
    }
  }, [activeId, paramId, selectedEquipmentId, setSelectedEquipmentId]);

  const creatableQuery = useTicketEquipmentQuery();
  const historyQuery = useEquipmentHistoryQuery(activeId);
  const ticketsQuery = useEquipmentTicketsQuery(activeId);
  const docsQuery = useQuery({
    queryKey: queryKeys.documents,
    queryFn: () => api.listDocuments(),
    enabled: Boolean(session),
  });

  const handleConfirm = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;
    setSelectedEquipmentId(trimmed);
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentHistory(trimmed) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentTickets(trimmed) });
    navigate(`/app/equipment/${encodeURIComponent(trimmed)}`);
  };

  const handleAskAbout = () => {
    if (activeId) {
      setSelectedEquipmentId(activeId);
    }
    navigate('/app/assistant');
  };

  const loading = Boolean(activeId) && (historyQuery.isFetching || ticketsQuery.isFetching);
  const error = historyQuery.error ?? ticketsQuery.error;

  return (
    <section className="panel" aria-labelledby="equipment-page-heading" data-testid="equipment-page">
      <div className="conversation-header">
        <div>
          <h1 id="equipment-page-heading" className="page-title">
            {t('equipment.page_heading')}
            {activeId ? ` — ${activeId}` : ''}
          </h1>
        </div>
        {activeId && (
          <button type="button" className="button touch-target" onClick={handleAskAbout}>
            {t('equipment.ask_about')}
          </button>
        )}
      </div>

      <form className="maintenance-form inline-confirm-form" onSubmit={handleConfirm}>
        <label htmlFor="equipment-hub-id">{t('equipment.id_label')}</label>
        <div className="inline-input-row">
          <input
            id="equipment-hub-id"
            list="equipment-hub-options"
            maxLength={100}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t('equipment.id_placeholder')}
          />
          <datalist id="equipment-hub-options">
            {creatableQuery.data?.map((eq) => <option key={eq} value={eq} />)}
          </datalist>
          <button
            type="submit"
            className="button-secondary touch-target"
            disabled={loading || !input.trim()}
          >
            {t('equipment.confirm_btn')}
          </button>
        </div>
      </form>

      {!activeId && <p className="note">{t('equipment.select_prompt')}</p>}

      {loading && <Loading>{t('equipment.loading')}</Loading>}

      {error &&
        (error instanceof ApiClientError && error.status === 403 ? (
          <AccessDeniedCard />
        ) : (
          <Notice problem={toProblem(error)} />
        ))}

      {activeId && !error && historyQuery.data && ticketsQuery.data && (
        <div className="equipment-hub-grid" data-testid="equipment-hub-content">
          <div className="hub-card">
            <h2>{t('equipment.open_tickets_heading')}</h2>
            {ticketsQuery.data.tickets.length > 0 && (
              <p className="notice notice-warn" role="status">
                {ticketsQuery.data.tickets.length === 1
                  ? t('equipment.duplicate_one')
                  : t('equipment.duplicate_many', { count: ticketsQuery.data.tickets.length })}
              </p>
            )}
            {ticketsQuery.data.tickets.length === 0 ? (
              <p>{t('equipment.no_open_tickets')}</p>
            ) : (
              <ul className="ticket-list">
                {ticketsQuery.data.tickets.map((ticket) => (
                  <li key={ticket.ticket_id}>
                    <Link to={`/app/tickets/${encodeURIComponent(ticket.ticket_id)}`}>
                      <strong>{ticket.ticket_id}</strong> — {ticket.title}
                    </Link>{' '}
                    <span className="badge badge-warn">
                      {ticket.status === 'open'
                        ? t('tickets.status_open')
                        : t('tickets.status_in_progress')}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="hub-card">
            <h2>{t('equipment.history_heading')}</h2>
            <HistoryTimeline records={historyQuery.data.records} />
          </div>

          <div className="hub-card">
            <h2>{t('documents.sidebar_heading')}</h2>
            {(docsQuery.data ?? []).length === 0 ? (
              <p>{t('documents.empty')}</p>
            ) : (
              <ul className="doc-list">
                {(docsQuery.data ?? []).map((doc) => (
                  <li key={doc.source_sha256}>
                    <Link to={`/app/documents/${encodeURIComponent(doc.source_sha256)}?page=1`}>
                      {doc.name}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      <p className="note">
        {creatableQuery.data?.length
          ? t('equipment.demo_note_creatable')
          : t('equipment.demo_note_unavailable')}
      </p>
    </section>
  );
}
