import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { ApiClientError, queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { AccessDeniedCard, Loading, Notice, toProblem } from '../../../shared/ui';
import { useEquipmentTicketsQuery, useTicketEquipmentQuery } from '../../equipment';

export function TicketsListPage() {
  const queryClient = useQueryClient();
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const setSelectedEquipmentId = useUiContextStore((s) => s.setSelectedEquipmentId);
  const [input, setInput] = useState(selectedEquipmentId);

  useEffect(() => {
    setInput(selectedEquipmentId);
  }, [selectedEquipmentId]);

  const creatableQuery = useTicketEquipmentQuery();
  const ticketsQuery = useEquipmentTicketsQuery(selectedEquipmentId);

  const handleConfirm = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;
    setSelectedEquipmentId(trimmed);
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentTickets(trimmed) });
  };

  return (
    <section className="panel" aria-labelledby="tickets-page-heading" data-testid="tickets-page">
      <h1 id="tickets-page-heading" className="page-title">
        {t('tickets.page_heading')}
      </h1>
      <p>{t('tickets.page_subtitle')}</p>

      <form className="maintenance-form inline-confirm-form" onSubmit={handleConfirm}>
        <label htmlFor="tickets-equipment-id">{t('equipment.id_label')}</label>
        <div className="inline-input-row">
          <input
            id="tickets-equipment-id"
            list="tickets-equipment-options"
            maxLength={100}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t('equipment.id_placeholder')}
          />
          <datalist id="tickets-equipment-options">
            {creatableQuery.data?.map((eq) => <option key={eq} value={eq} />)}
          </datalist>
          <button
            type="submit"
            className="button-secondary touch-target"
            disabled={ticketsQuery.isFetching || !input.trim()}
          >
            {t('equipment.confirm_btn')}
          </button>
        </div>
      </form>

      {!selectedEquipmentId && <p className="note">{t('equipment.select_prompt')}</p>}

      {selectedEquipmentId && ticketsQuery.isFetching && <Loading>{t('equipment.loading')}</Loading>}

      {selectedEquipmentId &&
        ticketsQuery.isError &&
        (ticketsQuery.error instanceof ApiClientError && ticketsQuery.error.status === 403 ? (
          <AccessDeniedCard />
        ) : (
          <Notice problem={toProblem(ticketsQuery.error)} />
        ))}

      {selectedEquipmentId && ticketsQuery.data && !ticketsQuery.isError && (
        <div data-testid="tickets-list-results">
          <p>
            {t('equipment.confirmed_label')} <strong>{ticketsQuery.data.equipment_id}</strong>
          </p>
          {ticketsQuery.data.tickets.length === 0 ? (
            <p>{t('equipment.no_open_tickets')}</p>
          ) : (
            <ul className="catalog-grid">
              {ticketsQuery.data.tickets.map((ticket) => (
                <li key={ticket.ticket_id} className="catalog-card">
                  <div className="catalog-card-info">
                    <strong>
                      {ticket.ticket_id} — {ticket.title}
                    </strong>
                    <span className="badge badge-warn">
                      {ticket.status === 'open'
                        ? t('tickets.status_open')
                        : t('tickets.status_in_progress')}
                    </span>
                  </div>
                  <div className="catalog-card-actions">
                    <Link
                      className="button button-secondary touch-target"
                      to={`/app/tickets/${encodeURIComponent(ticket.ticket_id)}`}
                    >
                      {t('tickets.view_detail')}
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
