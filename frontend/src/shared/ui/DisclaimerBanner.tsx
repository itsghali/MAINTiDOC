import { t } from '../i18n';

/**
 * Permanent regulatory / safety disclaimer required by PDF §1-2.
 */
export function DisclaimerBanner() {
  return (
    <div className="disclaimer-banner" role="note" data-testid="permanent-disclaimer">
      <span className="disclaimer-icon" aria-hidden="true">
        !
      </span>
      <span>{t('app.disclaimer')}</span>
    </div>
  );
}
