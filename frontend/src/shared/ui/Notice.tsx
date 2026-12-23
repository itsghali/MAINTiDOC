import { ApiClientError } from '../api/client';
import { t } from '../i18n';

export type Problem = { kind: 'denied' | 'unavailable' | 'other'; message: string };

export function isAborted(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError';
}

export function toProblem(error: unknown): Problem {
  if (error instanceof ApiClientError) {
    if (error.status === 403) {
      return {
        kind: 'denied',
        message: t('notice.denied_body'),
      };
    }
    if (error.status === 503 || error.status === 0) {
      return {
        kind: 'unavailable',
        message: t('notice.unavailable_body'),
      };
    }
    return { kind: 'other', message: error.message };
  }
  return { kind: 'other', message: t('notice.generic_error') };
}

export function Notice({ problem }: { problem: Problem }) {
  const title =
    problem.kind === 'denied'
      ? t('notice.denied_title')
      : problem.kind === 'unavailable'
        ? t('notice.unavailable_title')
        : null;

  return (
    <div
      role="alert"
      className={problem.kind === 'other' ? 'notice notice-warn' : 'notice notice-error'}
      data-kind={problem.kind}
    >
      {title && <strong>{title}</strong>}
      <p>{problem.message}</p>
    </div>
  );
}
