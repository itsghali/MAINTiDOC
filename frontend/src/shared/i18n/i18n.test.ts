import { describe, expect, it } from 'vitest';
import { FR_FR, t, translateErrorCode } from './index';

describe('i18n fr-FR dictionary', () => {
  it('contains the exact PDF §1-2 disclaimer wording', () => {
    expect(t('app.disclaimer')).toBe(
      'Outil d’aide documentaire — ne se substitue pas aux consignes de sécurité ni aux habilitations'
    );
  });

  it('interpolates parameters cleanly', () => {
    expect(t('citations.badge_label', { evidenceId: 'E1', page: 7 })).toBe('E1 · page 7');
    expect(t('assistant.turn_count_many', { count: 3 })).toBe('3 tours');
  });

  it('maps API error codes and HTTP status fallbacks', () => {
    expect(translateErrorCode('DRAFT_CONFLICT', 409)).toContain('Le brouillon a changé');
    expect(translateErrorCode('UNKNOWN_CUSTOM', 403)).toBe(FR_FR['error.ACCESS_DENIED']);
    expect(translateErrorCode('UNKNOWN_CUSTOM', 401)).toBe(FR_FR['error.AUTHENTICATION_REQUIRED']);
  });
});
