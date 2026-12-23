import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { DisclaimerBanner, Loading } from '../../../shared/ui';
import { useAuth } from '../providers/AuthProvider';

export function LoginPage() {
  const { platform, authChecked, reconnecting, status } = useAuth();
  const highContrast = useUiContextStore((s) => s.highContrast);

  return (
    <div className={highContrast ? 'login-shell theme-high-contrast' : 'login-shell'}>
      <header className="app-header">
        <strong className="app-header-brand">{t('app.brand')}</strong>
        <span className="app-header-subtitle">{t('app.subtitle')}</span>
        <div className="app-header-meta">
          <span className="badge">{platform.platformLabel}</span>
        </div>
      </header>
      <DisclaimerBanner />
      <main id="main-content" className="app-main">
        <div className="status-banner" role="status" aria-live="polite">
          {status}
        </div>
        {!authChecked ? (
          <Loading>{t('app.checking_session')}</Loading>
        ) : (
          <section id="welcome" className="welcome-section" aria-labelledby="login-heading">
            <p className="eyebrow">{t('login.eyebrow')}</p>
            <h1 id="login-heading">{t('login.heading')}</h1>
            <p>{t('login.description')}</p>
            {reconnecting && (
              <p className="notice notice-warn" role="status">
                {t('login.reconnecting')}
              </p>
            )}
            <a className="button touch-target" href={platform.loginHref}>
              {t('login.submit')}
            </a>
          </section>
        )}
      </main>
    </div>
  );
}
