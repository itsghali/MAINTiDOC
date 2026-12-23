import type { Channel } from '../api/types';
import { t } from '../i18n';

export interface PlatformAdapter {
  readonly isDesktopTauri: boolean;
  readonly channel: Channel;
  readonly platformLabel: string;
  readonly loginHref: string;
}

export function detectPlatform(): PlatformAdapter {
  const isTauri =
    typeof window !== 'undefined' &&
    ('__TAURI_INTERNALS__' in window || '__TAURI__' in window);
  return {
    isDesktopTauri: isTauri,
    channel: isTauri ? 'desktop_tauri' : 'web',
    platformLabel: isTauri ? t('platform.desktop_tauri') : t('platform.web'),
    loginHref: '/auth/login',
  };
}
