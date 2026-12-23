import { FR_FR, type MessageKey } from './fr-FR';

export type Locale = 'fr-FR';
export const DEFAULT_LOCALE: Locale = 'fr-FR';

const DICTIONARIES: Record<Locale, Record<MessageKey, string>> = {
  'fr-FR': FR_FR,
};

export function t(key: MessageKey, params?: Record<string, string | number>): string {
  const template = DICTIONARIES[DEFAULT_LOCALE][key];
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (_match, name: string) =>
    params[name] !== undefined ? String(params[name]) : `{${name}}`
  );
}

export function translateErrorCode(code: string, status: number): string {
  const key = `error.${code}` as MessageKey;
  if (key in FR_FR) {
    return FR_FR[key];
  }
  if (status === 401) return FR_FR['error.AUTHENTICATION_REQUIRED'];
  if (status === 403) return FR_FR['error.ACCESS_DENIED'];
  return FR_FR['notice.generic_error'];
}

export { FR_FR, type MessageKey };
