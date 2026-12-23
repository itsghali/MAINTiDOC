import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { ApiClientError, queryKeys } from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { AccessDeniedCard, Loading, Notice, toProblem } from '../../../shared/ui';
import { useEquipmentHistoryQuery, useTicketEquipmentQuery } from '../../equipment';
import { HistoryTimeline } from '../components/HistoryTimeline';

export function HistoryPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const setSelectedEquipmentId = useUiContextStore((s) => s.setSelectedEquipmentId);

  const paramEquipment = searchParams.get('equipment') ?? '';
  const activeEquipment = paramEquipment || selectedEquipmentId;
  const [input, setInput] = useState(activeEquipment);

  useEffect(() => {
    setInput(activeEquipment);
    if (paramEquipment && paramEquipment !== selectedEquipmentId) {
      setSelectedEquipmentId(paramEquipment);
    }
  }, [activeEquipment, paramEquipment, selectedEquipmentId, setSelectedEquipmentId]);

  const creatableQuery = useTicketEquipmentQuery();
  const historyQuery = useEquipmentHistoryQuery(activeEquipment);

  const handleConfirm = (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;
    setSelectedEquipmentId(trimmed);
    setSearchParams({ equipment: trimmed }, { replace: true });
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentHistory(trimmed) });
  };

  return (
    <section className="panel" aria-labelledby="history-page-heading" data-testid="history-page">
      <h1 id="history-page-heading" className="page-title">
        {t('history.page_heading')}
      </h1>
      <p>{t('history.page_subtitle')}</p>

      <form className="maintenance-form inline-confirm-form" onSubmit={handleConfirm}>
        <label htmlFor="history-equipment-id">{t('equipment.id_label')}</label>
        <div className="inline-input-row">
          <input
            id="history-equipment-id"
            list="history-equipment-options"
            maxLength={100}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t('equipment.id_placeholder')}
          />
          <datalist id="history-equipment-options">
            {creatableQuery.data?.map((id) => <option key={id} value={id} />)}
          </datalist>
          <button
            type="submit"
            className="button-secondary touch-target"
            disabled={historyQuery.isFetching || !input.trim()}
          >
            {t('equipment.confirm_btn')}
          </button>
        </div>
      </form>

      {!activeEquipment && <p className="note">{t('history.no_equipment_selected')}</p>}

      {activeEquipment && historyQuery.isFetching && <Loading>{t('equipment.loading')}</Loading>}

      {activeEquipment && historyQuery.isError && (
        historyQuery.error instanceof ApiClientError && historyQuery.error.status === 403 ? (
          <AccessDeniedCard />
        ) : (
          <Notice problem={toProblem(historyQuery.error)} />
        )
      )}

      {activeEquipment && historyQuery.data && !historyQuery.isError && (
        <div data-testid="history-results">
          <p>
            {t('equipment.confirmed_label')} <strong>{historyQuery.data.equipment_id}</strong>
          </p>
          <HistoryTimeline records={historyQuery.data.records} />
        </div>
      )}
    </section>
  );
}
