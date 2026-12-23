import { t } from '../../../shared/i18n';

interface HistoryTimelineProps {
  records: string[];
}

export function HistoryTimeline({ records }: HistoryTimelineProps) {
  if (records.length === 0) {
    return <p>{t('equipment.no_history')}</p>;
  }
  return (
    <ol className="timeline">
      {records.map((record, index) => (
        <li key={index}>{record}</li>
      ))}
    </ol>
  );
}
