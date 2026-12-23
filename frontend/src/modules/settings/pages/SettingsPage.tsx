import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { formatHealthBadge, useAuth } from '../../auth';

export function SettingsPage() {
  const { session, platform, healthStatus, healthReason } = useAuth();
  const highContrast = useUiContextStore((s) => s.highContrast);
  const setHighContrast = useUiContextStore((s) => s.setHighContrast);

  return (
    <section className="panel" aria-labelledby="settings-heading" data-testid="settings-page">
      <h1 id="settings-heading" className="page-title">
        {t('settings.page_heading')}
      </h1>

      <div className="settings-section">
        <h2>{t('settings.profile_heading')}</h2>
        <dl className="settings-dl">
          <dt>{t('settings.subject_label')}</dt>
          <dd data-testid="settings-subject">{session?.subject ?? '—'}</dd>
          <dt>{t('settings.platform_label')}</dt>
          <dd>{platform.platformLabel}</dd>
          <dt>{t('settings.language_label')}</dt>
          <dd>{t('settings.language_value')}</dd>
          {healthStatus && (
            <>
              <dt>{t('app.subtitle')}</dt>
              <dd>{formatHealthBadge(healthStatus, healthReason)}</dd>
            </>
          )}
        </dl>
      </div>

      <div className="settings-section">
        <h2>{t('settings.display_heading')}</h2>
        <label className="settings-checkbox touch-target">
          <input
            type="checkbox"
            checked={highContrast}
            onChange={(e) => setHighContrast(e.target.checked)}
          />
          <span>{t('settings.high_contrast_label')}</span>
        </label>
        <p className="conversation-item-meta">{t('settings.high_contrast_help')}</p>
      </div>

      <p className="note">{t('settings.boundary_note')}</p>
    </section>
  );
}
