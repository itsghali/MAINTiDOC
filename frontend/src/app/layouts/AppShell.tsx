import { useEffect, useRef } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { t } from '../../shared/i18n';
import { useUiContextStore } from '../../shared/store';
import { DisclaimerBanner } from '../../shared/ui';
import { formatHealthBadge, useAuth } from '../../modules/auth';

export function AppShell() {
  const { platform, session, healthStatus, healthReason, status, logout } = useAuth();
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const mobileNavOpen = useUiContextStore((s) => s.mobileNavOpen);
  const setMobileNavOpen = useUiContextStore((s) => s.setMobileNavOpen);
  const highContrast = useUiContextStore((s) => s.highContrast);

  const navToggleRef = useRef<HTMLButtonElement | null>(null);
  const navRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!mobileNavOpen) return;
    const firstLink = navRef.current?.querySelector<HTMLElement>('a[href]');
    firstLink?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        setMobileNavOpen(false);
        navToggleRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileNavOpen, setMobileNavOpen]);

  const equipmentRoute = selectedEquipmentId
    ? `/app/equipment/${encodeURIComponent(selectedEquipmentId)}`
    : '/app/equipment';

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    isActive ? 'nav-link touch-target is-active' : 'nav-link touch-target';

  const mobileLinkClass = ({ isActive }: { isActive: boolean }) =>
    isActive ? 'mobile-nav-link touch-target is-active' : 'mobile-nav-link touch-target';

  const handleSkipToMain = (event: React.MouseEvent<HTMLAnchorElement>) => {
    event.preventDefault();
    const main = document.getElementById('main-content');
    main?.focus();
    main?.scrollIntoView?.();
  };

  return (
    <div className={highContrast ? 'app-shell theme-high-contrast' : 'app-shell'}>
      <a className="skip-link" href="#main-content" onClick={handleSkipToMain}>
        {t('app.skip_to_main')}
      </a>

      <header className="app-header">
        <button
          ref={navToggleRef}
          type="button"
          className="button-secondary nav-menu-toggle touch-target"
          aria-expanded={mobileNavOpen}
          aria-controls="primary-navigation"
          aria-label={mobileNavOpen ? t('app.menu_close') : t('app.menu_open')}
          onClick={() => setMobileNavOpen(!mobileNavOpen)}
        >
          ☰
        </button>
        <strong className="app-header-brand">{t('app.brand')}</strong>
        <span className="app-header-subtitle">{t('app.subtitle')}</span>
        <div className="app-header-meta">
          <span className="badge">{platform.platformLabel}</span>
          {session && healthStatus && (
            <span
              className={
                healthStatus === 'warming' || healthStatus === 'starting'
                  ? 'badge badge-warn'
                  : healthStatus === 'degraded' || healthStatus === 'unavailable'
                    ? 'badge badge-error'
                    : 'badge'
              }
              title={healthReason ?? undefined}
            >
              {formatHealthBadge(healthStatus, healthReason)}
            </span>
          )}
          {session && (
            <>
              <span className="header-subject">{session.subject}</span>
              <button
                type="button"
                className="button-secondary touch-target"
                onClick={() => void logout()}
              >
                {t('app.logout')}
              </button>
            </>
          )}
        </div>
      </header>

      <DisclaimerBanner />

      <div className="app-body">
        <nav
          ref={navRef}
          id="primary-navigation"
          className={mobileNavOpen ? 'app-nav is-open' : 'app-nav'}
          aria-label={t('nav.primary_label')}
        >
          <ul className="nav-list">
            <li>
              <NavLink
                to="/app/assistant"
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.assistant')}
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/app/documents"
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.documents')}
              </NavLink>
            </li>
            <li>
              <NavLink
                to={equipmentRoute}
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.equipment')}
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/app/history"
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.history')}
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/app/tickets"
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.tickets')}
              </NavLink>
            </li>
            <li className="nav-separator" aria-hidden="true" />
            <li>
              <NavLink
                to="/app/settings"
                className={navLinkClass}
                onClick={() => setMobileNavOpen(false)}
              >
                {t('nav.settings')}
              </NavLink>
            </li>
          </ul>
        </nav>

        <main id="main-content" className="app-main" tabIndex={-1}>
          <div className="status-banner" role="status" aria-live="polite">
            {status}
          </div>
          <Outlet />
        </main>
      </div>

      <nav className="mobile-bottom-nav" aria-label={t('nav.mobile_label')}>
        <NavLink to="/app/assistant" className={mobileLinkClass}>
          {t('nav.assistant')}
        </NavLink>
        <NavLink to="/app/documents" className={mobileLinkClass}>
          {t('nav.documents')}
        </NavLink>
        <NavLink to="/app/tickets" className={mobileLinkClass}>
          {t('nav.tickets')}
        </NavLink>
      </nav>
    </div>
  );
}
