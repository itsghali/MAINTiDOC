import type { ReactNode } from 'react';
import { ApiClientError } from '../../shared/api/client';

export type Problem = { kind: 'denied' | 'unavailable' | 'other'; message: string };

export function isAborted(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError';
}

export function toProblem(error: unknown): Problem {
  if (error instanceof ApiClientError) {
    if (error.status === 403) {
      return {
        kind: 'denied',
        message: 'Vos droits actuels ne permettent pas cette opération. Contactez votre responsable maintenance.',
      };
    }
    if (error.status === 503 || error.status === 0) {
      return {
        kind: 'unavailable',
        message: 'Les réponses documentaires restent consultables. Réessayez dans un instant.',
      };
    }
    return { kind: 'other', message: error.message };
  }
  return { kind: 'other', message: 'Traitement indisponible. Réessayez.' };
}

const TITLES = { denied: 'Accès refusé', unavailable: 'Service de maintenance indisponible', other: null };

export function Notice({ problem }: { problem: Problem }) {
  const title = TITLES[problem.kind];
  return (
    <div role="alert" className={problem.kind === 'other' ? 'notice notice-warn' : 'notice notice-error'} data-kind={problem.kind}>
      {title && <strong>{title}</strong>}
      <p>{problem.message}</p>
    </div>
  );
}

/** Indeterminate on purpose: the server reports no measurable progress. */
export function Loading({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="loading">
      <span className="spinner" aria-hidden="true" />
      {children}
    </p>
  );
}
