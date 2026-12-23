import { t } from '../i18n';

interface AccessDeniedCardProps {
  message?: string;
}

export function AccessDeniedCard({ message }: AccessDeniedCardProps) {
  return (
    <div role="alert" className="notice notice-error access-denied-card" data-kind="denied" data-testid="access-denied-card">
      <strong>{t('notice.denied_title')}</strong>
      <p>{message ?? t('notice.denied_body')}</p>
    </div>
  );
}
