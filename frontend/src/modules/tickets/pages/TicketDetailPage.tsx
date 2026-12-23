import { Link, useParams } from 'react-router-dom';
import { ApiClientError } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { AccessDeniedCard, Loading, Notice, SafeMarkdown, toProblem } from '../../../shared/ui';
import { useEquipmentTicketsQuery } from '../../equipment';

export function TicketDetailPage() {
  const { id = '' } = useParams<{ id: string }>();
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const ticketsQuery = useEquipmentTicketsQuery(selectedEquipmentId);

  const ticket = ticketsQuery.data?.tickets.find((item) => item.ticket_id === id);

  return (
    <section className="panel" aria-labelledby="ticket-detail-heading" data-testid="ticket-detail-page">
      <div className="conversation-header">
        <h1 id="ticket-detail-heading" className="page-title">
          {t('tickets.detail_heading', { ticketId: id })}
        </h1>
        <Link className="button button-secondary touch-target" to="/app/tickets">
          {t('tickets.detail_back')}
        </Link>
      </div>

      {ticketsQuery.isFetching && <Loading>{t('equipment.loading')}</Loading>}

      {ticketsQuery.isError &&
        (ticketsQuery.error instanceof ApiClientError && ticketsQuery.error.status === 403 ? (
          <AccessDeniedCard />
        ) : (
          <Notice problem={toProblem(ticketsQuery.error)} />
        ))}

      {!ticketsQuery.isFetching && !ticketsQuery.isError && !ticket && (
        <p className="notice notice-warn" role="status">
          {t('tickets.detail_not_found')}
        </p>
      )}

      {!ticketsQuery.isError && ticket && (
        <dl className="settings-dl" data-testid="ticket-detail-body">
          <dt>{t('tickets.field_equipment')}</dt>
          <dd>{selectedEquipmentId}</dd>
          <dt>{t('tickets.field_title')}</dt>
          <dd>{ticket.title}</dd>
          <dt>{t('tickets.field_description')}</dt>
          <dd>
            <SafeMarkdown content={ticket.description} />
          </dd>
          <dt>{t('tickets.field_revision')}</dt>
          <dd>
            <span className="badge badge-warn">
              {ticket.status === 'open'
                ? t('tickets.status_open')
                : t('tickets.status_in_progress')}
            </span>
          </dd>
        </dl>
      )}
    </section>
  );
}
